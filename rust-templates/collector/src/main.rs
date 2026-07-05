use serde_json::{json, Value};
use std::time::{Duration, Instant};

fn agent() -> ureq::Agent {
    ureq::AgentBuilder::new()
        .timeout(Duration::from_secs(15))
        .user_agent("siberia-collector/0.1")
        .build()
}

fn main() {
    let started = Instant::now();
    let ag = agent();
    let result: Value = match ag.get("https://fapi.binance.com/fapi/v1/time").call() {
        Ok(resp) => resp.into_json().unwrap_or(json!({"error": "bad_json"})),
        Err(err) => json!({"error": err.to_string()}),
    };
    let payload = json!({
        "schema": "siberia.collector-sample/v1",
        "venue": "binance-usdm",
        "latency_ms": started.elapsed().as_millis(),
        "payload": result
    });
    println!("{}", serde_json::to_string_pretty(&payload).unwrap());
}

