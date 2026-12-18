p='./assets/factory_24v/parts/cables.py'; s=open(p).read()
head='WIRES: tuple[tuple[str, str, str, tuple[Point, ...]], ...] = ('
a=s.index(head)+len(head); b=s.index('\nWIRE_COLOURS')
rows=[]
for line in open('/dev/shm/factory_24v_work/cables/wire_plan.txt'):
    import ast
    st,label,cad,pts=ast.literal_eval(line.strip().rstrip(','))
    rows.append(f"    ({st!r}, {label!r}, {cad!r}, (" + ", ".join("(" + ", ".join(f"{c:.1f}" for c in p) + ")" for p in pts) + ")),")
s=s[:a]+"\n"+"\n".join(rows)+"\n)\n"+s[b:]
open(p,'w').write(s)
print(len(rows))
