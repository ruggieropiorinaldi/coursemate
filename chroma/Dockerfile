# ChromaDB server built from the Python package (same version as the client
# in backend/requirements.txt). Used instead of the prebuilt image, which can
# be slow or hard to download on some networks.
FROM python:3.12-slim

ENV PIP_NO_CACHE_DIR=1 \
    ANONYMIZED_TELEMETRY=FALSE \
    IS_PERSISTENT=TRUE

RUN pip install "chromadb==0.6.3" "posthog==5.4.0"

EXPOSE 8000
CMD ["chroma", "run", "--host", "0.0.0.0", "--port", "8000", "--path", "/chroma/chroma"]
