# yamlvalidator

Advanced YAML validator and best-effort auto-fixer.

## Features
- Validates YAML syntax
- Fixes common formatting issues like tabs and trailing whitespace
- Attempts conservative reindentation for broken indentation
- Writes normalized YAML output

## Usage

```bash
python yaml_auto_fix_advanced.py input.yaml [output.yaml]
```

If `output.yaml` is omitted, the script writes `input.yaml.fixed.yaml`.
