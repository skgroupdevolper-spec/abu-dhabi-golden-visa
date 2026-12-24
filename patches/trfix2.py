import re, sys
for p in sys.argv[1:]:
    s = open(p).read()
    n = re.subn(r"  if \(names\[cfg\.provider\] && !providerKey\(cfg\)\) return `Add your \$\{names\[cfg\.provider\]\} API key in Admin → [A-Za-z]+ to start translating`;\n",
                "  // A paid engine without its key is not a stop: Google (free) translates until the key is added.\n  void names;\n", s)
    open(p, 'w').write(n[0]); print(p, 'changed' if n[1] else 'unchanged')
