# ── Stage 1: compile ngx_brotli against the same nginx:alpine version ─────────
FROM nginx:alpine AS nginx-brotli-builder

RUN apk add --no-cache \
    git build-base openssl-dev pcre-dev zlib-dev linux-headers cmake

# Clone ngx_brotli and its brotli dependency.
RUN git clone --depth 1 --recurse-submodules \
    https://github.com/google/ngx_brotli /usr/local/src/ngx_brotli

# Build standalone brotli library into the directory ngx_brotli's linker expects.
RUN cmake -B /usr/local/src/ngx_brotli/deps/brotli/out \
    -S /usr/local/src/ngx_brotli/deps/brotli \
    -DCMAKE_BUILD_TYPE=Release && \
    cmake --build /usr/local/src/ngx_brotli/deps/brotli/out --config Release -- -j$(nproc)

# Download the same Nginx source version used in the base image and compile
# ONLY the brotli dynamic module (--with-compat keeps it ABI-compatible).
RUN NGINX_VERSION=$(nginx -v 2>&1 | sed 's|.*nginx/\([0-9.]*\).*|\1|') && \
    wget -qO- https://nginx.org/download/nginx-${NGINX_VERSION}.tar.gz | tar xz -C /tmp && \
    cd /tmp/nginx-${NGINX_VERSION} && \
    ./configure \
        --with-compat \
        --add-dynamic-module=/usr/local/src/ngx_brotli && \
    make modules && \
    mkdir -p /usr/lib/nginx/modules && \
    cp objs/ngx_http_brotli_filter_module.so objs/ngx_http_brotli_static_module.so \
       /usr/lib/nginx/modules/


# ── Stage 2: Python SSG build ──────────────────────────────────────────────────
FROM python:3.11-alpine AS builder

RUN apk add --no-cache build-base python3-dev jpeg-dev zlib-dev

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app
RUN python build.py --clean


FROM builder AS smoke-test
RUN python scripts/smoke_test.py


# ── Stage 4: Nginx runtime with brotli ────────────────────────────────────────
FROM nginx:alpine

ENV VIRTUAL_HOST=blog.chengbo.net
ENV LETSENCRYPT_HOST=blog.chengbo.net
ENV LETSENCRYPT_EMAIL=chengbo1983@gmail.com

# Copy compiled brotli modules into the runtime image.
COPY --from=nginx-brotli-builder /usr/lib/nginx/modules/ngx_http_brotli_filter_module.so \
     /usr/lib/nginx/modules/ngx_http_brotli_filter_module.so
COPY --from=nginx-brotli-builder /usr/lib/nginx/modules/ngx_http_brotli_static_module.so \
     /usr/lib/nginx/modules/ngx_http_brotli_static_module.so

# Inject load_module directives at the top of the main nginx.conf (main context only).
RUN sed -i '1s|^|load_module /usr/lib/nginx/modules/ngx_http_brotli_filter_module.so;\nload_module /usr/lib/nginx/modules/ngx_http_brotli_static_module.so;\n\n|' /etc/nginx/nginx.conf

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=smoke-test /app/output/ /usr/share/nginx/html/

CMD ["nginx", "-g", "daemon off;"]
