ENTRY { display } {} {}
FUNCTION {start}
{ "\begin{thebibliography}{10}" write$ newline$ }
FUNCTION {entry}
{ "\bibitem{" write$ cite$ write$ "}" write$ newline$ display write$ newline$ }
FUNCTION {finish}
{ "\end{thebibliography}" write$ newline$ }
FUNCTION {misc} {entry}
FUNCTION {article} {entry}
FUNCTION {techreport} {entry}
READ
EXECUTE {start}
ITERATE {entry}
EXECUTE {finish}
