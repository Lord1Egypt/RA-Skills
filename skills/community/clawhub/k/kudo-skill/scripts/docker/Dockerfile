# kudo with its nine tools, in the versions that kudo was tested with.
# Every download has a fixed checksum or commit. A new version needs a new test first.
FROM debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c AS base

FROM base AS fetch
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git unzip bzip2
COPY --chmod=755 docker/fetch.sh /usr/local/bin/fetch

FROM fetch AS nmap
RUN apt-get install -y --no-install-recommends build-essential libssl-dev libpcap-dev libpcre2-dev liblua5.4-dev \
      libssh2-1-dev zlib1g-dev
WORKDIR /build
# The checksum belongs to the file whose signature was checked with Nmap's key
RUN fetch https://nmap.org/dist/nmap-7.993.tar.bz2 \
      270e55f04915bfcecb5db8feb959d4c5ba86a48c094520a4f1c07571e1c79c59 nmap.tar.bz2 \
 && tar xjf nmap.tar.bz2 --strip-components=1 \
 && ./configure --prefix=/opt/nmap --without-zenmap --without-ndiff --without-ncat --without-nping > /dev/null \
 && make -j4 > /dev/null 2>&1 && make install > /dev/null && strip /opt/nmap/bin/nmap && rm -rf /opt/nmap/share/man
# The Remote Desktop script of 7.993 ends with a program error. This is the official fix, nmap/nmap#3592
RUN sed -i -E 's/pcall\(Response\.([A-Za-z]+)\.parse\(data\)\)/pcall(Response.\1.parse, data)/' /opt/nmap/share/nmap/nselib/rdp.lua \
 && [ "$(grep -c 'pcall(Response.[A-Za-z]*.parse, data)' /opt/nmap/share/nmap/nselib/rdp.lua)" = 2 ]

FROM golang:1.27.5-bookworm@sha256:d545147393d9f53226bb60624f0f53a6173493c9d3eb456ec800e15b9152036e AS nerva
COPY --chmod=755 docker/fetch.sh /usr/local/bin/fetch
RUN fetch --git praetorian-inc/nerva v1.94.8 310a1a02d51040d4093e4627fd7b336d371572c7 /build
WORKDIR /build
# The released version tries logins. Only these checks stay, and none of them logs in
RUN KEEP='redis|redissentinel|memcached|mongodb|cassandra|mysql|mysqlx|mssql|oracledb|db2|sybase|firebird|kafka/kafkaNew|kafka/kafkaOld|zookeeper|nats|amqp|activemq|docker' \
 && sed -i -E "\#plugins/services/#{\#services/($KEEP)\"#!d}; \#plugins/fingerprinters\"#d" pkg/scan/plugin_list.go \
 && [ "$(grep -c 'plugins/services/' pkg/scan/plugin_list.go)" = 19 ] \
 && CGO_ENABLED=0 go build -trimpath -buildvcs=false -ldflags '-s -w -buildid=' -o /out/nerva-db ./cmd/nerva

FROM fetch AS binaries
ARG TARGETARCH
WORKDIR /build
RUN case "$TARGETARCH" in \
      amd64) NUCLEI=ea63d4ae232808cd7c6bc00d0142428e231fab59dae01042246097d195835ab6 \
             NAABU=6b93fd5d512fc571398cc1c3aae47afcd8573741a4cb9245ff6b30e88700b2e7 \
             GRYPE=eac3d7bfde660dcf286c32da3e470e1dd957fe5fe31bf4b32967587b35fb28fe ;; \
      arm64) NUCLEI=8044e3d9768ba0a744b2872c1a87e813006f013da97ca9f50f7661a4203bec07 \
             NAABU=855d3d383183ff9d8549f889cfb4c0530882942973d1dfa7a19d34c0345901dc \
             GRYPE=aa47fcf12b17facbb55c7d620ce2eb819e2bc4a2fd3f1b5a67c416532cb5f145 ;; \
      *) echo "no tools for $TARGETARCH" >&2; exit 1 ;; \
    esac \
 && G=https://github.com \
 && fetch $G/projectdiscovery/nuclei/releases/download/v3.11.1/nuclei_3.11.1_linux_$TARGETARCH.zip $NUCLEI nuclei.zip \
 && fetch $G/projectdiscovery/naabu/releases/download/v2.8.0/naabu_2.8.0_linux_$TARGETARCH.zip $NAABU naabu.zip \
 && fetch $G/anchore/grype/releases/download/v0.124.0/grype_0.124.0_linux_$TARGETARCH.tar.gz $GRYPE grype.tar.gz \
 && mkdir /out && unzip -q nuclei.zip nuclei -d /out && unzip -q naabu.zip naabu -d /out && tar xzf grype.tar.gz -C /out grype

FROM fetch AS scripts
# Some checks of Nuclei follow a redirect to any host. That host can be excluded or belong to somebody else, so every
# check stays on the host that it was started for.
RUN fetch --git testssl/testssl.sh v3.2.5 4f17be931a9d60f3f987975aea8221f1a8eaf7aa /opt/testssl \
 && fetch --git projectdiscovery/nuclei-templates v10.5.4 e7a2f7f0267cc447568b0463bf398a85685e6793 /opt/nuclei-templates \
 && grep -rlE '^ +redirects: true' /opt/nuclei-templates | xargs sed -i -E 's/^( +)redirects: true/\1host-redirects: true/' \
 && ! grep -rqE '^ *-? *redirects: *(true|yes|on)' /opt/nuclei-templates \
 && fetch --git darkoperator/dnsrecon 1.7.0 d02e5affe723ac5a67a5379e7eb708a53bc6a6cf /build/dnsrecon
# The address ranges of CDN and cloud providers, state of 27 December 2026. BadDNS and kudo read the same list.
RUN mkdir /opt/providers && fetch https://raw.githubusercontent.com/blacklanternsecurity/cloudcheck/f178e451059b85f51f481fe7c317961c8b6f406b/cloud_providers_v3.json \
      ed691ec668403a20619e143e037d669bed2dc621007df788120ebf7c509c2913 /opt/providers/cloud_providers_v3.json

FROM base AS python
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3 python3-dev gcc libc6-dev
COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /usr/local/bin/
COPY docker/python /build
COPY docker/requirements.txt /build/kudo.txt
COPY --from=scripts /build/dnsrecon /build/dnsrecon-src
COPY --chmod=755 docker/limit-baddns.sh /usr/local/bin/limit-baddns
ENV UV_PYTHON_INSTALL_DIR=/opt/python UV_EXCLUDE_NEWER=2026-12-27 UV_LINK_MODE=copy UV_NO_CACHE=1
# Each tool gets its own environment, because their packages do not fit together. DNSRecon needs Python 3.14.
RUN set -e; uv python install -q 3.14.11 \
 && for tool in kudo bbot baddns ssh-audit dnsrecon; do \
      version=/usr/bin/python3; [ $tool != dnsrecon ] || version=3.14.11; \
      uv venv -q --python $version /opt/$tool && uv pip install -q --python /opt/$tool --require-hashes -r /build/$tool.txt; \
    done \
 && uv pip install -q --python /opt/dnsrecon --no-deps --build-constraints /build/dnsrecon-build.txt /build/dnsrecon-src \
 && for copy in /opt/baddns /opt/bbot; do limit-baddns $copy/lib/python3*/site-packages/baddns/lib/httpmanager.py; done

FROM base AS kudo
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl python3 bind9-dnsutils bind9-utils openssl \
      socat procps bsdextrautils iproute2 libpcap0.8 libpcre2-8-0 liblua5.4-0 libssh2-1 libcap2-bin \
 && rm -rf /var/lib/apt/lists/*
COPY --from=nmap /opt/nmap /opt/nmap
COPY --from=nerva /out/ /usr/local/bin/
COPY --from=binaries /out/ /usr/local/bin/
COPY --from=scripts /opt/ /opt/
COPY --from=python /opt/ /opt/
RUN for name in nmap:/opt/nmap/bin/nmap testssl.sh:/opt/testssl/testssl.sh bbot:/opt/bbot/bin/bbot baddns:/opt/baddns/bin/baddns \
        ssh-audit:/opt/ssh-audit/bin/ssh-audit dnsrecon:/opt/dnsrecon/bin/dnsrecon; do \
      ln -s "${name#*:}" "/usr/local/bin/${name%%:*}"; done \
 # Only these two programs may send raw packets. Nothing runs as root.
 && setcap cap_net_raw+ep /opt/nmap/bin/nmap && setcap cap_net_raw+ep /usr/local/bin/naabu \
 && mkdir -m 1777 /cache /home/kudo \
 # BBOT wants to install compilers and archive programs, unless it finds this mark. The modules in use need none of them
 && /opt/bbot/bin/python -I -c 'import mmh3, orjson; from bbot.core.helpers.depsinstaller.installer import DepsInstaller as D; print(mmh3.hash(orjson.dumps(D.CORE_DEPS, option=orjson.OPT_SORT_KEYS)))' \
      > /opt/bbot/installed-mark && grep -qE '^-?[0-9]+$' /opt/bbot/installed-mark
# 755, because kudo is not root here. After umask 077, only the owner could read what somebody has cloned
COPY --chmod=755 docker/no-write-requests.sh /usr/local/bin/no-write-requests
COPY --chmod=755 config /opt/kudo/config/
# The list of checks that the safe profile selects is made once, and the build stops if it is not the reviewed one.
RUN export HOME=/tmp/build XDG_CONFIG_HOME=/tmp/build && mkdir -p /tmp/build/nuclei && cp /opt/nuclei-templates/.nuclei-ignore /tmp/build/nuclei/ \
 && nuclei -duc -no-stdin -ud /opt/nuclei-templates -profile /opt/kudo/config/nuclei-readonly.yml -tl 2> /dev/null \
      | grep '\.yaml$' | sed 's#^[^/]#/opt/nuclei-templates/&#' | sort > /opt/kudo/config/nuclei-selected.txt \
 && echo '14e3d5c7acd3cc685222ccdd921a1ddfe8500d017f755994a1593b5ef771b24b  /opt/kudo/config/nuclei-selected.txt' | sha256sum -c - \
 && no-write-requests /opt/kudo/config/nuclei-selected.txt \
 # grep ends with an error for a batch of files without a match, so the number of files is what counts
 && { xargs grep -lE '^ +tags:.*\bkev\b' < /opt/kudo/config/nuclei-selected.txt || true; } > /opt/kudo/config/nuclei-known-exploited.txt \
 && test "$(wc -l < /opt/kudo/config/nuclei-known-exploited.txt)" -eq 139 \
 && rm -rf /tmp/build
COPY --chmod=755 src /opt/kudo/src
# kudo knows the meaning of every name that this Nmap can report. After an update of Nmap, new names need a place in names.py.
# The list is Nmap's data and has Nmap's licence, so it is made here and not published with kudo
RUN { awk '/^(soft)?match / { sub("^ssl/", "", $2); print $2 }' /opt/nmap/share/nmap/nmap-service-probes; \
      awk '!/^#/ && NF { print $1 }' /opt/nmap/share/nmap/nmap-rpc; } | LC_ALL=C sort -u > /opt/kudo/src/kudo/names.txt \
 && echo '5f4f30ceb21e62679a9e189d21df8fb1e877a511d2b446ca4f32580a6223fb77  /opt/kudo/src/kudo/names.txt' | sha256sum -c -
ENV PATH=/usr/local/bin:/usr/bin:/bin HOME=/home/kudo PYTHONPATH=/opt/kudo/src PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1 \
    NMAP_PRIVILEGED=1 TZ=UTC LANG=C.UTF-8
ENTRYPOINT ["/opt/kudo/bin/python", "-m", "kudo.cli"]
