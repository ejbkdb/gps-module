# RC15 all-in-one toolchain: hardware (KiCad 10, Freerouting, KiKit),
# firmware (Zephyr + Zephyr SDK arm toolchain), programming (pyOCD, OpenOCD)
# and host tests (gcc, Node.js). Every version is pinned so the image is
# reproducible and works offline once built.
FROM kicad/kicad:10.0.8-full

ARG FREEROUTING_VERSION=2.6.0
ARG ZEPHYR_VERSION=v4.5.0
ARG ZEPHYR_SDK_VERSION=1.0.1
ARG PYOCD_VERSION=0.46.1
ARG KIKIT_VERSION=1.8.1

USER root
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        git make cmake ninja-build gperf ccache device-tree-compiler \
        wget curl ca-certificates xz-utils file bzip2 \
        python3-venv python3-pip python3-dev \
        gcc g++ libc6-dev \
        openocd libusb-1.0-0 usbutils \
        nodejs \
        poppler-utils zip unzip \
    && rm -rf /var/lib/apt/lists/*

# Python tools. KiKit and pyOCD have conflicting pins, so each gets its own
# venv; both can still import KiCad's pcbnew module.
ENV VIRTUAL_ENV=/opt/venv PATH=/opt/venv/bin:$PATH
RUN python3 -m venv --system-site-packages $VIRTUAL_ENV \
    && pip install --no-cache-dir "west==1.5.0" "pyocd==${PYOCD_VERSION}" \
    && python3 -m venv --system-site-packages /opt/kikit \
    && /opt/kikit/bin/pip install --no-cache-dir "kikit==${KIKIT_VERSION}" \
    && ln -s /opt/kikit/bin/kikit /usr/local/bin/kikit

# Freerouting autorouter. The CLI build bundles its own Java 25 runtime.
RUN mkdir -p /opt/freerouting && cd /opt/freerouting \
    && wget -q https://github.com/freerouting/freerouting/releases/download/v${FREEROUTING_VERSION}/freerouting-cli-${FREEROUTING_VERSION}-linux-x64.tar.gz \
    && tar xzf freerouting-cli-${FREEROUTING_VERSION}-linux-x64.tar.gz \
    && rm freerouting-cli-${FREEROUTING_VERSION}-linux-x64.tar.gz \
    && bin=$(find /opt/freerouting -type f -name 'freerouting*' -perm -u+x | head -1) \
    && test -n "$bin" && ln -s "$bin" /usr/local/bin/freerouting

# Zephyr SDK: minimal bundle + the arm-zephyr-eabi toolchain only.
RUN cd /opt \
    && wget -q https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v${ZEPHYR_SDK_VERSION}/zephyr-sdk-${ZEPHYR_SDK_VERSION}_linux-x86_64_minimal.tar.xz \
    && tar xf zephyr-sdk-${ZEPHYR_SDK_VERSION}_linux-x86_64_minimal.tar.xz \
    && rm zephyr-sdk-${ZEPHYR_SDK_VERSION}_linux-x86_64_minimal.tar.xz \
    && mv zephyr-sdk-${ZEPHYR_SDK_VERSION} zephyr-sdk \
    && cd zephyr-sdk && ./setup.sh -t arm-zephyr-eabi -c
ENV ZEPHYR_SDK_INSTALL_DIR=/opt/zephyr-sdk ZEPHYR_TOOLCHAIN_VARIANT=zephyr

# Zephyr tree with only the modules an nRF52832 BLE app needs.
RUN west init -m https://github.com/zephyrproject-rtos/zephyr --mr ${ZEPHYR_VERSION} /opt/zephyrproject \
    && cd /opt/zephyrproject \
    && west config manifest.project-filter -- '-.*,+cmsis,+cmsis_6,+hal_nordic,+segger,+tinycrypt,+mbedtls' \
    && west update --narrow --fetch-opt=--depth=1 \
    && pip install --no-cache-dir -r zephyr/scripts/requirements-base.txt \
    && chmod -R a+rX /opt/zephyrproject
ENV ZEPHYR_BASE=/opt/zephyrproject/zephyr
# Record zephyr.base now so west never needs to write into the read-only tree.
RUN cd /opt/zephyrproject && west config zephyr.base zephyr && west config zephyr.base-prefer configfile

# pyOCD target pack is built in for nRF52832; cache dir must be writable.
ENV PYOCD_CACHE_DIR=/tmp/pyocd XDG_CACHE_HOME=/tmp HOME=/home/kicad
RUN git config --system --add safe.directory '*'

USER kicad
WORKDIR /work
CMD ["bash"]
