"""OpenTelemetry configuration and initialization for garth-relay."""

import structlog
from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logger = structlog.get_logger(__name__)


def setup_telemetry(app: FastAPI, project_id: str | None = None) -> None:
    """Initialize OpenTelemetry tracer provider, exporter, and auto-instrumentations.

    Args:
        app: The FastAPI application instance to instrument.
        project_id: Optional GCP Project ID. If not provided, it will be auto-detected.
    """
    logger.info("Initializing OpenTelemetry tracing", gcp_project_id=project_id)

    try:
        # 1. Initialize TracerProvider
        provider = TracerProvider()

        # 2. Configure Google Cloud Trace exporter
        # If project_id is None or empty, CloudTraceSpanExporter will auto-detect from the environment.
        gcp_project = project_id if project_id else None
        exporter = CloudTraceSpanExporter(project_id=gcp_project)

        # BatchSpanProcessor is recommended for production performance (runs exporter in background thread)
        span_processor = BatchSpanProcessor(exporter)
        provider.add_span_processor(span_processor)

        # Set the global tracer provider
        trace.set_tracer_provider(provider)

        # 3. Instrument FastAPI
        # This automatically traces incoming requests, timing, route matching, etc.
        FastAPIInstrumentor.instrument_app(app)

        # 4. Instrument HTTPX
        # This traces outgoing requests to external APIs (Garmin, Google Health/Fitbit)
        HTTPXClientInstrumentor().instrument()

        logger.info("OpenTelemetry tracing successfully configured")

    except Exception as e:
        logger.error("Failed to configure OpenTelemetry tracing", error=str(e))
