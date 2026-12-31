# Writing tools

A tool is a function registered with `@registry.tool`. The model sees its name,
its docstring and a schema built from its type hints.

## Names

- The function name is the tool name. It must be unique in the registry.
- Use `snake_case`, verb first: `read_file`, `search_notes`, `set_timer`.
- Name parameters for what they hold, with units if needed: `max_lines`, `minutes`.
- Do not use `*args`, `**kwargs`, a leading underscore or `model_config`.
  These are accepted today but do not work.

## Descriptions

- A docstring is required. All of it is sent to the model, so write it for the model.
- Say what the tool does and what it returns in one or two sentences.
- Say when to use it if another tool is similar.
- Leave out implementation notes and `Args:` sections.
- Describe and limit parameters in the type hint:

  ```python
  minutes: Annotated[int, Field(ge=1, le=180, description="Length of the timer")]
  ```

- Use `Literal` for a fixed set of values.
- Every parameter needs a type hint. One without a default is required.
- Types are strict: `"5"` is not accepted for an `int`. Unknown arguments are rejected.

## Return values

- Return a `str`, or a value `json.dumps` accepts. A string is sent as it is.
- Convert models, dates and paths first. Returning one is an `execution_error`.
- Do not return `NaN` or infinity.
- Keep results short, and say so when you cut one off.
- Say plainly when nothing was found: `no notes match "backoff"`.

## Errors

- Raise an exception. Do not return an error string, because it is marked as success.
- The model receives `ExceptionType: message`, so say what was wrong and what to try:
  `FileNotFoundError: no file at src/a.py. Paths are relative to the project root.`
- Never put keys, tokens or other secrets in a message.

| `error_kind` | Meaning | Repair advice added |
|---|---|---|
| `unknown_tool` | No tool has that name | yes |
| `bad_json` | Arguments are not valid JSON | yes |
| `invalid_arguments` | Arguments do not match the schema | yes |
| `execution_error` | The tool raised, or its result could not be encoded | no |

## Repair rate

27 of 30 bad calls repaired (90%), with `recursive/flint-v1.1:free`, on 2026-12-31.

The cases are in `tests/tools/bad_calls.json`. To measure again:
`python -m scratch.repair_rate`.
