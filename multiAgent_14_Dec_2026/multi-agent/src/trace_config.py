import os
from pathlib import Path

from dotenv import load_dotenv


def configure_tracing() -> None:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")

    #for viewing traces locally in Foundry Toolkit VS Code Extension
    if os.environ.get("ENVIRONMENT", "").strip().lower() == "local":
        #for request and response to be shown in traces
        os.environ.setdefault("TRACELOOP_TRACE_CONTENT", "true")

        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.langchain import LangchainInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        provider = TracerProvider(
            resource=Resource.create(
                {"service.name": os.environ.get("OTEL_SERVICE_NAME", "multi-agent-22Dec2026")}
            )
        )
        provider.add_span_processor(
            BatchSpanProcessor(
                OTLPSpanExporter(
                    endpoint=os.environ.get(
                        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
                        #Endpoint of Foundry Toolkit VS Code Extension for traces
                        "http://localhost:4318/v1/traces",
                    )
                )
            )
        )
        trace.set_tracer_provider(provider)
        LangchainInstrumentor().instrument()
    else: #for viewing traces in Microsoft Foundry
        from azure.identity import DefaultAzureCredential
        from microsoft.opentelemetry import use_microsoft_opentelemetry

        agent_id = os.environ.get("OTEL_AGENT_ID", "").strip()
        agent_name = os.environ.get("OTEL_SERVICE_NAME", "").strip()
        if not agent_id or not agent_name:
            raise ValueError("Set OTEL_AGENT_ID and OTEL_SERVICE_NAME.")

        use_microsoft_opentelemetry(
            enable_azure_monitor=True,
            azure_monitor_exporter_credential=DefaultAzureCredential(),
            disable_logging=True,
            instrumentation_options={
                "langchain": {
                    "enabled": True,
                    "agent_id": agent_id,
                    "agent_name": agent_name,
                },
            },
        )