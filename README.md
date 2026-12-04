# ULA Lang & Studio

A lightweight programming language with a native Windows desktop IDE.

## Features

- Variables and arithmetic
- Conditional statements
- Repeat loops
- Console input and output
- Syntax highlighting
- Integrated code editor
- Windows executable
- Windows installer
- 20 automated interpreter tests

## Download

https://github.com/ula24-03/ula-lang/releases

## Example

```ula
let x = 25
let y = 15
print x + y

repeat 5
    print "Hello ULA"
end
```

## Development

```powershell
py src/interpreter.py examples/main.ula
py ide/studio.py
py -m unittest discover -s tests -v
```

## Roadmap

- Independent lexer and expression parser
- Functions and arrays
- Standard library
- Bytecode compiler
- Virtual machine
- Debugger
