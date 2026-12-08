from prometheus_client import Counter, Gauge, Histogram

DISCOVERY_EVENTS = Counter("dex_discovery_events_total", "Discovery events accepted", ["source"])
DISCOVERY_ERRORS = Counter("dex_discovery_errors_total", "Discovery errors", ["kind"])
EVALUATIONS = Counter("dex_token_evaluations_total", "Token evaluation results", ["decision"])
TRADE_REQUESTS = Counter("dex_trade_requests_total", "Trade executions created", ["status"])
APPROVALS = Counter("dex_trade_approvals_total", "Manual approval outcomes", ["status"])
VERIFICATIONS = Counter(
    "dex_blockchain_verifications_total", "Blockchain verification results", ["status"]
)
RPC_LATENCY = Histogram("dex_solana_rpc_latency_seconds", "Solana RPC latency", ["method"])
RPC_ERRORS = Counter("dex_solana_rpc_errors_total", "Solana RPC errors", ["method"])
WORKER_AVAILABLE = Gauge("dex_worker_available", "Temporal worker availability")
QUEUE_BACKLOG = Gauge("dex_queue_backlog", "Temporal task queue backlog")
