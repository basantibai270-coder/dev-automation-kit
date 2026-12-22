# DevForge — Developer Tools & Automation Kit

A zero-dependency Python 3 CLI for checking developer environment health, scaffolding ready-to-test starter projects, safely scanning workspace build/cache artifacts, inspecting local Git repositories, and generating an XSS-safe HTML workstation report.

Repository: https://github.com/basantibai270-coder/dev-automation-kit

## Commands

Run directly with Python 3.10+ (zero `pip install` needed):

```bash
# Check installed tools, Git author config, and *.pub SSH keys
python run_devforge.py doctor

# Scaffold a new project (python | node | web)
python run_devforge.py scaffold my-app --template python --dest ./projects

# Scan build/cache directories in safe dry-run mode (pass --apply to delete)
python run_devforge.py clean-scan ./projects

# Summarize local Git repositories read-only
python run_devforge.py git-summary ./projects

# Generate an HTML workstation dashboard report
python run_devforge.py report ./projects --out workstation-report.html
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```
