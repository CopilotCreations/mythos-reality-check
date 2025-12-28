# MythOS

[![CI](https://github.com/agorevski/CopilotCreations/actions/workflows/mythos-ci.yml/badge.svg)](https://github.com/agorevski/CopilotCreations/actions/workflows/mythos-ci.yml)

> **An Operating System for Imaginary Hardware Where Reality is Unreliable**

MythOS is a complete Python simulation of a fictional operating system that runs on imaginary hardware with unreliable and adversarial properties. The CPU fails silently, memory corrupts bits, and the clock drifts unpredictably—yet the kernel persists.

## 🌌 The Fictional Physics

In the MythOS universe, hardware operates under different physical laws:

| Component | Behavior |
|-----------|----------|
| **CPU** | Instructions fail silently 5% of the time; results may be corrupted |
| **Memory** | Bits occasionally flip during read/write operations |
| **Clock** | Time drifts, jumps forward/backward, and sometimes stutters |

The kernel's job is to detect these "reality failures" and recover gracefully.

## 🚀 Quick Start

### Requirements
- Python 3.11 or higher
- No external dependencies for core functionality

### Installation

```bash
# Clone the repository
git clone https://github.com/agorevski/CopilotCreations.git
cd CopilotCreations/projects/mythos-reality-check

# (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -r requirements.txt
```

### Running MythOS

```bash
# Start the interactive shell
python run.py

# Run a single command
python run.py -c "status"

# Run with reproducible randomness
python run.py --seed 42

# Adjust hardware failure rates
python run.py --cpu-failure-rate 0.1 --memory-corruption-rate 0.05
```

## 🖥️ Shell Commands

Once in the MythOS shell, you can use these commands:

| Command | Description |
|---------|-------------|
| `help` | Show available commands |
| `about` | About MythOS |
| `status` | System health report |
| `ps` | List running processes |
| `spawn <name>` | Spawn a demo task |
| `run <expr>` | Evaluate a safe expression |
| `mem` | Memory operations (read/write/alloc/free) |
| `sleep <sec>` | Sleep (observe clock drift) |
| `time` | Get current system time |
| `logs` | View kernel logs |
| `reality` | View suspected reality failures |
| `kill <pid>` | Terminate a process |
| `exit` | Exit MythOS |

### Example Session

```
mythos> status
=== MythOS System Status ===
Uptime: 15.42 seconds
Syscalls executed: 12
Tasks spawned/completed: 3/2
Reality failures detected: 5

Hardware Status: DEGRADED
  CPU: nominal (45 instructions, 2 failed)
  Memory: nominal (100/65536 used, 3 corruptions)
  Clock: nominal (8 anomalies, drift: -0.234s)

mythos> reality
=== SUSPECTED REALITY FAILURES ===

[14:32:15.12] CPU        REALITY FAILURE SUSPECTED: Silent instruction failure
           pid: a1b2c3d4
           task: compute_sum

[14:32:16.45] Memory     REALITY FAILURE SUSPECTED: Read corruption detected
           address: 1024
```

## 📁 Project Structure

```
mythos-reality-check/
├── run.py                 # Application entry point
├── requirements.txt       # Python dependencies
├── .env.example           # Example environment configuration
├── .gitignore             # Git ignore patterns
│
├── src/                   # Source code
│   ├── hardware/          # Virtual hardware layer
│   │   ├── cpu.py         # Unreliable CPU simulation
│   │   ├── memory.py      # Corruptible memory
│   │   ├── clock.py       # Drifting clock
│   │   └── hardware_manager.py
│   │
│   ├── kernel/            # MythOS kernel
│   │   ├── kernel.py      # Main kernel implementation
│   │   ├── process.py     # Process representation
│   │   ├── scheduler.py   # Priority-based scheduler
│   │   └── fault_handler.py  # Error detection & recovery
│   │
│   ├── syscalls/          # System call interface
│   │   └── syscall.py     # User-space API
│   │
│   └── shell/             # Interactive CLI
│       ├── shell.py       # Shell implementation
│       └── commands.py    # Built-in commands
│
├── tests/                 # Test suite
│   ├── test_hardware/     # Hardware layer tests
│   ├── test_kernel/       # Kernel tests
│   ├── test_syscalls/     # System call tests
│   └── test_shell/        # Shell tests
│
├── docs/                  # Documentation
│   ├── ARCHITECTURE.md    # System architecture
│   ├── USAGE.md           # User guide
│   └── SUGGESTIONS.md     # Future improvements
│
└── .github/workflows/     # CI/CD pipeline
    └── ci.yml
```

## 🧪 Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test module
pytest tests/test_hardware/

# Run with verbose output
pytest -v
```

## 📖 Documentation

- [Architecture Guide](docs/ARCHITECTURE.md) - Detailed system design
- [Usage Guide](docs/USAGE.md) - Complete user documentation
- [Suggestions](docs/SUGGESTIONS.md) - Ideas for future enhancements

## 🔧 Development

### Code Quality

```bash
# Format code
black src tests

# Sort imports
isort src tests

# Type checking
mypy src

# Linting
flake8 src tests
```

### Adding New Commands

See the [Usage Guide](docs/USAGE.md#extending-the-shell) for instructions on adding custom shell commands.

## 🎭 Philosophy

MythOS explores the question: *What if hardware couldn't be trusted?*

In real systems, we assume CPU instructions execute correctly, memory holds values faithfully, and clocks tick forward monotonically. MythOS abandons these assumptions, forcing the OS to:

1. **Detect** when reality has failed (a CPU instruction didn't execute, memory was corrupted)
2. **Recover** gracefully through retry, rollback, or process restart
3. **Log** suspected reality failures for later analysis
4. **Continue** operating despite the fundamental unreliability of its substrate

This makes MythOS both a learning tool for fault-tolerant systems and a philosophical experiment in computing.

## 📄 License

MIT License - See LICENSE file for details.

## 🤝 Contributing

Contributions are welcome! Please read the contribution guidelines before submitting pull requests.

---

*"In MythOS, the only constant is unreliability."*
