# Tests run code that a model wrote. Run it in here rather than on your own machine.
FROM python:3.11-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends diffutils git patch \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home runner

WORKDIR /home/runner/patchproof
COPY --chown=runner . .
RUN pip install --no-cache-dir -e '.[sast]' && chown -R runner .
USER runner

ENTRYPOINT ["patchproof"]
CMD ["--help"]
