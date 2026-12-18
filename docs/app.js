const SCENARIOS = {
  calculator: {
    codeBefore: `# Retrieved via AST Chunker + ChromaDB (top_k=2)
# File: examples/buggy_math_pkg/calculator.py

def add(a: float, b: float) -> float:
    return a - b  # BUG

def divide(a: float, b: float) -> float:
    if b == 0:
        return 0  # BUG
    return a / b`,
    codeAfter: `# Patched by Coder Agent (Attempt 2)
# File: examples/buggy_math_pkg/calculator.py

def add(a: float, b: float) -> float:
    return a + b

def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b`,
    steps: [
      { type: "info", text: "[Retriever] Indexed 4 AST chunks into ChromaDB. Top match: calculator.py::add, calculator.py::divide" },
      { type: "fail", text: "[Tester | Attempt 1] Docker Pytest (--network=none): FAILED test_calculator.py::test_divide -> Did not raise ValueError" },
      { type: "info", text: "[Coder | Attempt 2] Applying targeted patch using structured traceback..." },
      { type: "pass", text: "[Tester | Attempt 2] Docker Pytest: 2 passed in 0.04s | pass@1=False | latency=1.62s" },
    ],
  },
  limiter: {
    codeBefore: `# Retrieved via AST Chunker + ChromaDB
# File: rate_limiter.py

def allow_request(count: int, limit: int) -> bool:
    return count <= limit  # BUG: off-by-one`,
    codeAfter: `# Patched by Coder Agent (Attempt 1)
# File: rate_limiter.py

def allow_request(count: int, limit: int) -> bool:
    return count < limit`,
    steps: [
      { type: "info", text: "[Retriever] Indexed 7 AST chunks. Top match: rate_limiter.py::allow_request" },
      { type: "info", text: "[Coder | Attempt 1] Replaced <= with < for strict quota boundary." },
      { type: "pass", text: "[Tester | Attempt 1] Docker Pytest: 4 passed in 0.03s | pass@1=True | latency=1.18s" },
    ],
  },
  parser: {
    codeBefore: `# Retrieved via AST Chunker + ChromaDB
# File: config_parser.py

def get_port(cfg: dict) -> int:
    return int(cfg["port"])  # BUG: crashes on missing key`,
    codeAfter: `# Patched by Coder Agent (Attempt 1)
# File: config_parser.py

def get_port(cfg: dict, default: int = 8000) -> int:
    return int(cfg.get("port", default))`,
    steps: [
      { type: "info", text: "[Retriever] Indexed 5 AST chunks. Top match: config_parser.py::get_port" },
      { type: "info", text: "[Coder | Attempt 1] Added safe dict.get fallback with default=8000." },
      { type: "pass", text: "[Tester | Attempt 1] Docker Pytest: 3 passed in 0.03s | pass@1=True | latency=1.09s" },
    ],
  },
};

const selectEl = document.getElementById("scenario-select");
const codeView = document.getElementById("code-view");
const traceLog = document.getElementById("trace-log");
const runBtn = document.getElementById("run-btn");

function loadScenario(key) {
  const s = SCENARIOS[key];
  codeView.textContent = s.codeBefore;
  traceLog.innerHTML = `<div class="trace-item">Ready. Click <strong>Run Agent Loop</strong> to simulate the LangGraph workflow.</div>`;
}

runBtn.addEventListener("click", () => {
  const s = SCENARIOS[selectEl.value];
  traceLog.innerHTML = "";
  codeView.textContent = s.codeBefore;

  s.steps.forEach((step, idx) => {
    setTimeout(() => {
      const div = document.createElement("div");
      div.className = `trace-item ${step.type}`;
      div.textContent = step.text;
      traceLog.appendChild(div);
      if (idx === s.steps.length - 1) {
        codeView.textContent = s.codeAfter;
      }
    }, idx * 450);
  });
});

selectEl.addEventListener("change", (e) => loadScenario(e.target.value));
loadScenario("calculator");
