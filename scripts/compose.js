// The one place prompt text is assembled. build_pack.py puts it in the page; check_pack.py runs the same code.
function compose(P,p,lens){
  const a=P.audiences[lens],guards=(p.guards||[]).map(g=>P.guards[g]);
  return [p.core,...guards,p.look?'Visual idea: '+p.look:'',p.neutral?'':(a[p.kind]||a.all),p.kind==='pretest'?'':P.rule,P.formats[p.kind]].filter(Boolean).join('\n\n');
}
