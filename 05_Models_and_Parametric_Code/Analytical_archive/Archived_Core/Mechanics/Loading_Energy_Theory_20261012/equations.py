from html import escape
def i(s):return '<mi>'+escape(s)+'</mi>'
def o(s):return '<mo>'+escape(s)+'</mo>'
def n(s):return '<mn>'+str(s)+'</mn>'
def t(s):return '<mtext>'+escape(s)+'</mtext>'
def r(*v):return '<mrow>'+''.join(v)+'</mrow>'
def sub(a,b):return '<msub>'+i(a)+i(b)+'</msub>'
def sup(a,b):return '<msup>'+a+i(b)+'</msup>'
def f(a,b):return '<mfrac>'+a+b+'</mfrac>'
def sqrt(a):return '<msqrt>'+a+'</msqrt>'
def par(a):return r(o('('),a,o(')'))
def sep():return '<mspace width="1em"/>'
def der(a,b,partial=False):return f(r(o('∂') if partial else i('d'),a),r(o('∂') if partial else i('d'),b))
def E(s):return sub('E',s)
def k(s):return sub('K',s)
B=sup(i('ΔE'),'‡')
EQ={
'equilibrium':r(E('y'),o('='),n(0),o(','),sep(),sub('K','α'),o('='),E('yy'),o(','),sep(),sub('F','α'),o('='),E('U')),
'barrier_derivative':r(B,o('='),sub('E','S'),o('−'),sub('E','A'),o(','),sep(),der(B,i('U')),o('='),sub('F','S'),o('−'),sub('F','A')),
'conditional':r(i('Φ'),par(r(i('q'),o(';'),i('U'))),o('='),i('E'),par(r(i('q'),o(','),sup(i('z'),'*'),o(';'),i('U'))),o(','),sep(),E('z'),o('='),n(0),o(','),sep(),i('Q'),o('='),sub('Φ','q')),
'schur':r(der(sup(i('z'),'*'),i('q'),True),o('='),o('−'),sup(E('zz'),'−1'),E('zq'),o(','),sep(),sub('K','eff'),o('='),E('qq'),o('−'),E('qz'),sup(E('zz'),'−1'),E('zq')),
'fold':r(i('Φ'),o('='),sub('Φ','c'),o('−'),i('a'),i('δ'),i('x'),o('+'),f(r(i('c'),sup(i('x'),'3')),n(3)),o('+'),i('…'),o(','),sep(),i('δ'),o('='),sub('U','c'),o('−'),i('U')),
'fold_scaling':r(sub('x','A,S'),o('='),o('±'),sqrt(f(r(i('a'),i('δ')),i('c'))),o(','),sep(),B,o('='),f(r(n(4),sup(i('a'),'3/2')),r(n(3),sqrt(i('c')))),sup(i('δ'),'3/2'),o(','),sep(),sub('Φ','xx'),o('='),o('±'),n(2),sqrt(r(i('a'),i('c'),i('δ')))),
'sensitivity':r(der(i('y'),i('p')),o('='),o('−'),sup(i('K'),'−1'),E('yp'),o(','),sep(),der(B,i('p')),o('='),sub('E','p,S'),o('−'),sub('E','p,A')),
'fold_sensitivity':r(der(sub('U','c'),i('p')),o('='),o('−'),f(r(sup(i('v'),'T'),E('yp')),r(sup(i('v'),'T'),E('yU'))),o(','),sep(),i('K'),i('v'),o('='),n(0)),
'machine':r(sub('Π','tot'),o('='),i('E'),par(r(i('y'),o(';'),i('U'))),o('+'),f(sub('k','m'),n(2)),sup(par(r(i('D'),o('−'),i('U'))),'2'),o(','),sep(),E('U'),o('='),sub('k','m'),par(r(i('D'),o('−'),i('U')))),
'machine_schur':r(sub('K','machine'),o('='),E('yy'),o('−'),f(r(E('yU'),E('Uy')),r(E('UU'),o('+'),sub('k','m')))),
'balance':r(sub('E','A'),o('−'),sub('E','B'),o('+'),sub('W','pert'),o('='),sub('T','B'),o('−'),sub('T','A'),o('+'),sub('D','diss')),
'material':r(i('ψ'),o('='),sub('C','10'),par(r(sup(i('J'),'−2/3'),t('tr'),par(r(sup(sub('F','3'),'T'),sub('F','3'))),o('−'),n(3))),o('+'),f(sup(par(r(i('J'),o('−'),n(1))),'2'),sub('D','1')),o(','),sep(),der(i('ψ'),sub('λ','3'),True),o('='),n(0)),
}
def mathml(key):return '<math xmlns="http://www.w3.org/1998/Math/MathML" display="block">'+EQ[key]+'</math>'
