# Security Policy

PyTerrel processes local configuration and terrain files. Treat all input files as untrusted.

Supported security practices:

- No network access is required at runtime.
- NetCDF support is optional and imported only when requested.
- Pickle output is write-only from PyTerrel; do not load `.sav` files from untrusted sources unless you control the environment.
- Report security issues privately to the project maintainers before public disclosure.
