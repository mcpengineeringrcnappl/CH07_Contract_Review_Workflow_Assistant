from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider


class Telemetry:
    def __init__(self):
        resource = Resource.create({"service.name": "contract-review-workflow-assistant"})
        self.tracer_provider = TracerProvider(resource=resource)
        self.tracer = self.tracer_provider.get_tracer("contract-review-workflow-assistant")
        self.metric_reader = InMemoryMetricReader()
        self.meter_provider = MeterProvider(resource=resource, metric_readers=[self.metric_reader])
        meter = self.meter_provider.get_meter("contract-review-workflow-assistant")
        self.request_counter = meter.create_counter("contract.http.requests", unit="{request}")
        self.tool_counter = meter.create_counter("contract.mcp.tool_calls", unit="{call}")
        self.request_latency = meter.create_histogram("contract.http.duration", unit="ms")
        self.request_count = 0
        self.tool_call_count = 0

    def record_request(self, route: str, method: str, status: int, duration_ms: int):
        attributes = {"http.route": route, "http.request.method": method, "http.response.status_code": status}
        self.request_counter.add(1, attributes)
        self.request_latency.record(duration_ms, attributes)
        self.request_count += 1

    def record_tool(self, name: str, outcome: str, duration_ms: int):
        attributes = {"mcp.tool.name": name, "mcp.outcome": outcome}
        self.tool_counter.add(1, attributes)
        self.request_latency.record(duration_ms, attributes)
        self.tool_call_count += 1

    def snapshot(self):
        self.metric_reader.get_metrics_data()
        return {"service": "contract-review-workflow-assistant", "request_count": self.request_count,
                "mcp_tool_call_count": self.tool_call_count,
                "exporter": "in-memory; no external telemetry endpoint configured"}

    def shutdown(self):
        self.meter_provider.shutdown()
        self.tracer_provider.shutdown()
