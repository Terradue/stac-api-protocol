<!--
Copyright 2026 Terradue

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Deploy with Uvicorn

Run `stac-api-protocol` as `stac_api_protocol.main:app`. Install Uvicorn and
exactly one registered service provider in the same Python environment, following
[Install and run](install.md) and [Register a service factory](register-service.md).
Discovery happens at import time; missing or duplicate registrations stop startup.
The exported `app` is an application instance, so do not pass `--factory`.

## Start the server

For direct local access:

```bash
python -m uvicorn stac_api_protocol.main:app \
  --host 127.0.0.1 --port 8000 --no-proxy-headers
```

For containers, bind to `0.0.0.0` so traffic can reach the container port.
Use your container platform or process supervisor for restarts and shutdown.
Reserve `--reload` for development. Size worker counts according to the provider's
memory and backend connection requirements: each worker loads its own application.

## Preserve public URLs behind a reverse proxy

The adapter obtains the catalogue root from
`str(request.base_url).rstrip("/")`. It uses this value for landing-page links
and passes it as `base_url` to provider catalogue operations. Queryables responses
also derive their `$id` from the request URL. Correct public URLs therefore depend
on the deployment's proxy configuration.

For a TLS-terminating proxy at `10.0.0.5`, for example:

```bash
python -m uvicorn stac_api_protocol.main:app \
  --host 0.0.0.0 --port 8000 \
  --proxy-headers --forwarded-allow-ips=10.0.0.5
```

Replace the example address with the proxy address seen by Uvicorn. Restrict
backend access to that proxy. Configure it to preserve the public `Host`, including
any non-default port, and set `X-Forwarded-Proto: https` for public HTTPS traffic.
The trusted proxy must replace untrusted client-supplied forwarding headers.

`--proxy-headers` enables forwarded scheme and client-address handling;
`--forwarded-allow-ips` selects trusted peers. Avoid `*` unless only trusted proxies
can connect. See the [Uvicorn HTTP settings](https://uvicorn.dev/settings/#http).

Uvicorn's [proxy-header middleware](https://github.com/Kludex/uvicorn/blob/main/uvicorn/middleware/proxy_headers.py)
does not restore the hostname from `X-Forwarded-Host`. If an ingress rewrites
`Host` to an internal routing hostname, request-derived links use that hostname.
Adding trusted IPs cannot fix this; arrange for the public `Host` to reach the app.

The adapter has no built-in public-base-URL environment variable.
`ASF_GATEWAY_PUBLIC_URL`, used by a separate gateway in some deployment examples,
is not an adapter setting and does not change `request.base_url`.

## Serve under a path prefix

For a public root of `https://api.example.com/stac`, configure the proxy to strip
`/stac` before forwarding, then add `--root-path /stac`:

```bash
python -m uvicorn stac_api_protocol.main:app \
  --host 0.0.0.0 --port 8000 \
  --proxy-headers --forwarded-allow-ips=10.0.0.5 \
  --root-path /stac
```

A public request for `/stac/collections` must reach the backend as `/collections`.
`--root-path` describes the external mount point; it does not configure proxy
routing or rewrite rules. Omit it when exposed at `/`. Do not rely on
`X-Forwarded-Prefix` to set it automatically.

With the public host and scheme preserved, `request.base_url` is
`https://api.example.com/stac/`, and the provider receives
`https://api.example.com/stac`. FastAPI also uses the root path for documentation
and OpenAPI access. See [FastAPI behind a proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/).

## Run in Knative Serving

Package the adapter, Uvicorn, and your registered provider in the image. Use this
command in a shell entrypoint:

```sh
exec python -m uvicorn stac_api_protocol.main:app \
  --host 0.0.0.0 --port "${PORT:-8080}" \
  --proxy-headers --forwarded-allow-ips=127.0.0.1
```

The shell expands `PORT`; a literal `${PORT:-8080}` in an exec-form container
argument will not expand. Ensure the configured container port matches the listener.

Knative's [queue-proxy implementation](https://github.com/knative/serving/blob/main/pkg/queue/sharedmain/main.go)
forwards to the user container on `127.0.0.1` without overriding `Host`, which is
why this command trusts loopback. Verify the connecting address if your platform
changes this topology.

The public ingress must still preserve `Host` and forward the public scheme.
For example, an upstream Contour gateway that rewrites `Host` to a Knative routing
hostname can cause links to advertise that hostname. Configure public-domain
routing so the application receives the intended host. Loopback trust alone
cannot recover a rewritten hostname. Add `--root-path /stac` when an upstream
gateway strips that public prefix, as described above.

## Verify through the public endpoint

Run these checks against the URL clients actually use, including any prefix.
They require `curl` and `jq`:

```sh
api='https://api.example.com/stac'
curl -fsS "$api/" | jq -r '.links[] | [.rel, .href] | @tsv'
curl -fsS "$api/collections" | jq -r '.links[] | [.rel, .href] | @tsv'
curl -fsS "$api/queryables" | jq -r '."$id"'
curl -fsS "$api/openapi.json" > /dev/null
```

The landing page's `self` should be `https://api.example.com/stac/`, its `data`
link should be `https://api.example.com/stac/collections`. Since v0.4.0, the
queryables `$id` is supplied by the provider and is not rewritten by the adapter;
check it against your provider configuration. Inspect provider-generated
navigation links too. Open the public `/stac/docs` URL in a browser and check that
its schema loads.

| Symptom | What to check |
| --- | --- |
| Links use `http` for public HTTPS | The ingress sends `X-Forwarded-Proto: https` and Uvicorn trusts the connecting proxy. |
| Links contain an internal hostname or port | The received `Host` contains the public authority. `X-Forwarded-Host` alone is insufficient. |
| Links omit `/stac` | Set `--root-path /stac` for the externally mounted application. |
| Prefixed requests return 404 | The ingress strips the prefix and forwards to the correct backend route. |
| Landing links are correct but provider links are wrong | The provider uses the supplied `base_url` for navigation links. |

A successful localhost check alone does not validate public ingress headers or
prefix handling.
