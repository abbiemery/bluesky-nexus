# Image for running the bluesky-nexus HDF5 writer as a service.
#
# The writer is selected by the module passed as arguments, e.g.
#   docker run IMAGE zmq  /data <zmq_ip> <zmq_port>
#   docker run IMAGE kafka /data <brokers> <group> <topic>
#   docker run IMAGE stomp --output-dir /data --host <stomp_host> --port <stomp_port>
#     (or set BLUESKY_NEXUS_ROOT_OUTPUT_DIRECTORY, BLUESKY_NEXUS_STOMP_HOST and
#     BLUESKY_NEXUS_STOMP_PORT with -e)

# The devcontainer should use the developer target and run as root with podman
# or docker with user namespaces.
FROM ghcr.io/diamondlightsource/ubuntu-devcontainer:resolute AS developer

# Add any system dependencies for the developer/build environment here
RUN apt-get update -y && apt-get install -y --no-install-recommends \
    graphviz \
    && apt-get dist-clean


# The build stage installs the context into the venv
FROM developer AS build

# Change the working directory to the `app` directory
# and copy in the project
WORKDIR /app
COPY . /app
RUN chmod o+wrX .

# Tell uv sync to install python in a known location so we can copy it out later
ENV UV_PYTHON_INSTALL_DIR=/python

# Sync the project without its dev dependencies
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --no-dev --extra zmq --extra kafka --extra stomp --managed-python


# The runtime stage copies the built venv into a runtime container
FROM ubuntu:resolute AS runtime

# Copy the python installation from the build stage
COPY --from=build /python /python

# Copy the environment, but not the source code
COPY --from=build /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH

# Readable by any uid, so k8s can run the pod as the uid that should own the data.
RUN chmod -R o+rX /app /python

# Default output directory; mount a volume here.
RUN mkdir -p /data && chown 1000:1000 /data

USER 1000

ENTRYPOINT ["bluesky-nexus"]
CMD ["--help"]
