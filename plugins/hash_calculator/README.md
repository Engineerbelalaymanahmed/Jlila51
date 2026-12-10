# Hash Calculator (Example Plugin)

A fully working example plugin -- proof that Jlila51's Plugin SDK actually works, not just a theoretical demo. It is not part of the installed package; it's loaded dynamically at runtime from `plugins/`.

## Usage
```bash
jlila51 run hash_calculator "some text"
jlila51 run hash_calculator "some text" --json
```

## Returns
MD5, SHA1, SHA256, and SHA512 of the input text (or of a file, if called from code with `is_file=True`).
