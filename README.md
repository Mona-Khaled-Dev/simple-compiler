# simple-compiler
phases 1-3 of the compiler.

# How to run

Needs Python 3. Install Flask once: `pip install -r requirements.txt`

- Web UI: `python app.py`, then open http://127.0.0.1:5000
- Terminal: `python main.py` and type the program, ending with a line that says `END`,
  or `python main.py program.txt` to read the program from a file
- Tests: `python -m unittest discover tests`

# Language Grammar

Notation: `→` means "can be replaced by", `|` means "or", `λ` is the empty string.
Lowercase names are non-terminals. Everything else (including `ID` and `num`) is a terminal.
The start symbol of Part B is `program`.

## Part A: Lexical rules (Phase 1, lexer)

```
ID      → letter IDB | _ IDB
IDB     → letter IDB | digit IDB | λ
num     → digit nums fraction
nums    → digit nums | λ
fraction → . digit nums | λ
letter  → a | b | ... | z | A | B | ... | Z | _
digit   → 0 | 1 | ... | 9
```

Reserved words: `int`  `float`  `double`  `for`  `if`  `return`
Operators: `=`  `+`  `-`  `*`  `/`  `%`  `<`  `>`  `<=`  `>=`  `==`  `!=`  `++`  `--`
Punctuation: `(`  `)`  `{`  `}`  `;`  `,`

## Part B: Syntax rules (Phase 2, parsers)

```
program       → function program | λ
function      → type ID ( params ) { body }
params        → type ID paramtail | λ
paramtail     → , type ID paramtail | λ
body          → statement body | λ
statement     → declaration | assignment ; | increment ; | decrement ;
              | call ; | ifstmt | floop | return_stmt
declaration   → type idlist ; | type ID = expression ;
idlist        → ID idlisttail
idlisttail    → , ID idlisttail | λ
type          → int | float | double
assignment    → ID = expression
increment     → ID ++
decrement     → ID --
ifstmt        → if ( condition ) { body }
floop         → for ( assignment ; condition ; update ) { body }
update        → increment | decrement | assignment
condition     → operand op operand
op            → < | > | <= | >= | == | !=
expression    → term etail
etail         → + term etail | - term etail | λ
term          → operand ttail
ttail         → * operand ttail | / operand ttail | % operand ttail | λ
operand       → num | ID | call | ( expression )
call          → ID ( args )
args          → expression argtail | λ
argtail       → , expression argtail | λ
return_stmt   → return expression ;
```
