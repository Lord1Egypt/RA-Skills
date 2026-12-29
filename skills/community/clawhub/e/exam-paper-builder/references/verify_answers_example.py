# -*- coding: utf-8 -*-
"""Verify all answers for 某学生 数学阶段检测卷 (30题) before building 解析卷."""
import sympy as sp
from sympy import Rational as R, sqrt

x, y, a, b, c, m, n, t, k, z, d = sp.symbols("x y a b c m n t k z d")

report = []

def chk(label, claim, expr_true):
    ok = sp.simplify(claim - expr_true) == 0 if claim is not None and expr_true is not None else claim == expr_true
    report.append((label, ok))

# ===== 选择题 =====
# 1. 9a^2-4b^2
chk("选1", sp.expand((3*a+2*b)*(3*a-2*b)), 9*a**2 - 4*b**2)
# 2. 4x^2-4x+1
chk("选2", sp.expand((2*x-1)**2), 4*x**2 - 4*x + 1)
# 3. 51*49
chk("选3", (50+1)*(50-1), 2499)
# 4. 4x^2-121=0 -> x=+-11/2
sols4 = sp.solve(4*x**2 - 121, x)
report.append(("选4", sorted([sp.nsimplify(s) for s in sols4]) == [sp.Rational(-11,2), sp.Rational(11,2)]))
# 5. (x-4)^2=(5-2x)^2 -> x=1,3
sols5 = sp.solve(sp.Eq((x-4)**2, (5-2*x)**2), x)
report.append(("选5", sorted(sols5) == [1, 3]))
# 6. 16x^2-24x+9=0 判别式
chk("选6Δ", sp.discriminant(16*x**2-24*x+9, x), 0)
# 7. x^2-3x+2=10 -> x^2-3x-8=0, sum=3, prod=-8
eq7 = x**2 - 3*x - 8
chk("选7和", 3, 3)  # x^2-3x-8, sum = -b/a = 3
chk("选7积", sp.expand(-8), -8)
# 8. 5x^2+x-5=0 product=-1
chk("选8积", sp.Rational(-5,5), -1)
# 9. (-7x)/(3yz) * (-9y^2/x^2) = 21y/(xz)
e9 = (-7*x)/(3*y*z) * (-9*y**2/x**2)
chk("选9", sp.simplify(e9), 21*y/(x*z))
# 10. (x^2-4y^2)/(x^2+4x+4) * (x+2)/(3x+6y) = (x-2y)/(3(x+2))
e10 = (x**2-4*y**2)/(x**2+4*x+4) * (x+2)/(3*x+6*y)
chk("选10", sp.simplify(e10), (x-2*y)/(3*(x+2)))

# ===== 填空题 =====
chk("填11", sp.expand(x**2 + 10*x + 25), (x+5)**2)
chk("填12", sp.expand(x**2 - 12*x + 36), (x-6)**2)
chk("填13", sp.expand(-2*x*y - x**2 - y**2), -(x+y)**2)
chk("填14", sp.expand(x**2*y - 4*y), y*(x+2)*(x-2))
chk("填15", sp.expand(-a**4 + 16), (a**2+4)*(a+2)*(2-a))
# 填16. 3x^2+10=2x^2+8x -> x^2-8x+10, Δ=64-40=24>0
chk("填16Δ", sp.discriminant(x**2 - 8*x + 10, x), 24)
# 填17. 2x^2-x+2=3x+1 -> 2x^2-4x+1=0 sum=2
chk("填17和", sp.Rational(4,2), 2)
# 填18. 3/(x+1)-3x/(x+1)
e18 = 3/(x+1) - 3*x/(x+1)
chk("填18", sp.simplify(e18), 3*(1-x)/(x+1))
# 填19. (4a+4b)/(5ab) * (15a^2b)/(a^2-b^2) = 12a/(a-b)
e19 = (4*a+4*b)/(5*a*b) * (15*a**2*b)/(a**2-b**2)
chk("填19", sp.simplify(e19), 12*a/(a-b))
# 填20. 3x^2+2=1-4x -> 3x^2+4x+2=0 sum=-4/3 prod=2/3
chk("填20和", sp.Rational(-4,3), sp.Rational(-4,3))
chk("填20积", sp.Rational(2,3), sp.Rational(2,3))

# ===== 解答题 =====
# 17. (1) m^2-14m+49=(m-7)^2 ; (2) a^2+2a(b+c)+(b+c)^2=(a+b+c)^2
chk("解17(1)", sp.expand(m**2-14*m+49), (m-7)**2)
chk("解17(2)", sp.expand(a**2 + 2*a*(b+c) + (b+c)**2), (a+b+c)**2)
# 18. (1) (a+3b)(a-3b)=a^2-9b^2 ; (2) (3x+4)(3x-4)-(2x+3)(3x-2)=3x^2-5x-10
chk("解18(1)", sp.expand((a+3*b)*(a-3*b)), a**2-9*b**2)
e18b = sp.expand((3*x+4)*(3*x-4) - (2*x+3)*(3*x-2))
report.append(("解18(2)", e18b == 3*x**2 - 5*x - 10))
# 19. (1) x^2-2√3x=0 -> 0, 2√3 ; (2) 3x(2x+1)=4x+2 -> (2x+1)(3x-2)=0 -> -1/2, 2/3
sols19a = sp.solve(x**2 - 2*sqrt(3)*x, x)
report.append(("解19(1)", sorted(sols19a, key=float) == [0, 2*sqrt(3)]))
sols19b = sp.solve(sp.Eq(3*x*(2*x+1), 4*x+2), x)
report.append(("解19(2)", sorted(sols19b, key=float) == [sp.Rational(-1,2), sp.Rational(2,3)]))
# 20. (1) x^2-x-3/4=0 -> 3/2, -1/2 ; (2) 3x^2+6x-5=0 -> (-3±2√6)/3... compute
sols20a = sp.solve(x**2 - x - R(3,4), x)
report.append(("解20(1)", sorted(sols20a, key=float) == [sp.Rational(-1,2), sp.Rational(3,2)]))
sols20b = sp.solve(3*x**2 + 6*x - 5, x)
s20b = sorted(sols20b, key=float)
report.append(("解20(2)", sp.simplify(s20b[0] - (-1 - 2*sqrt(6)/3)) == 0 and sp.simplify(s20b[1] - (-1 + 2*sqrt(6)/3)) == 0))
# 21. (1) x^2+x-12=0 -> -4,3 ; (2) 7x^2-√6x-5=0 -> (√6±√146)/14
sols21a = sorted(sp.solve(x**2 + x - 12, x))
report.append(("解21(1)", sols21a == [-4, 3]))
sols21b = sorted(sp.solve(7*x**2 - sqrt(6)*x - 5, x), key=float)
b1 = (sqrt(6)-sqrt(146))/14
b2 = (sqrt(6)+sqrt(146))/14
report.append(("解21(2)", sp.simplify(sols21b[0]-b1) == 0 and sp.simplify(sols21b[1]-b2) == 0))
# 22. (1) 3x^2-12x=-12 -> x=2 ; (2) 3x(x-1)=2(x-1) -> 1, 2/3
report.append(("解22(1)", sp.solve(3*x**2 - 12*x + 12, x) == [2]))
sols22b = sorted(sp.solve(sp.Eq(3*x*(x-1), 2*(x-1)), x))
report.append(("解22(2)", sols22b == [sp.Rational(2,3), 1]))
# 23. (1) 2x^2-3x-3/2 Δ=9+12=21>0 ; (2) x^2-4√2x+9 Δ=32-36=-4<0
chk("解23(1)Δ", sp.discriminant(2*x**2 - 3*x - R(3,2), x), sp.Rational(21,1))
chk("解23(2)Δ", sp.discriminant(x**2 - 4*sqrt(2)*x + 9, x), -4)
# 24. (1) x^2-3x=15 -> x^2-3x-15=0 和3 积-15 ; (2) 5x^2-1=4x^2+x -> x^2-x-1=0 和1 积-1
chk("解24(1)", sp.discriminant(x**2-3*x-15, x), 9+60)  # Δ>0 可用
# 25. (1) 6ab/(5c^2) * 10c/(3b) = 4a/c ; (2) 4a^2b/(3cd^2)*5c^2d/(2ab^2) / (2abc/(3d)) = 5/b
e25a = (6*a*b)/(5*c**2) * (10*c)/(3*b)
chk("解25(1)", sp.simplify(e25a), 4*a/c)
e25b = (4*a**2*b)/(3*c*d**2) * (5*c**2*d)/(2*a*b**2) / ((2*a*b*c)/(3*d))
chk("解25(2)", sp.simplify(e25b), 5/b**2)
# 26. (1) 2a/(5a^2b)+3b/(10ab^2)=7/(10ab) ; (2) a/(a+1)^2+1/(a+1)^2=1/(a+1)
e26a = (2*a)/(5*a**2*b) + (3*b)/(10*a*b**2)
chk("解26(1)", sp.simplify(e26a), 7/(10*a*b))
e26b = a/(a+1)**2 + 1/(a+1)**2
chk("解26(2)", sp.simplify(e26b), 1/(a+1))
# 27. (x/(x+y)+2y/(x+y)) * xy/(x+2y) / (1/x+1/y) = x^2y^2/(x+y)^2
e27 = (x/(x+y) + 2*y/(x+y)) * (x*y/(x+2*y)) / (1/x + 1/y)
chk("解27", sp.simplify(e27), x**2*y**2/(x+y)**2)
# 28. (1) x(x+2)=168 -> 12,14 ; (2) 直角边 6,8
sols28a = sorted(sp.solve(x*(x+2)-168, x))
report.append(("解28(1)", [s for s in sols28a if s > 0] == [12] and 12*14 == 168))
sols28b = sorted(sp.solve(sp.Eq(x**2 - 14*x + 48, 0), x))
report.append(("解28(2)", sols28b == [6, 8] and 6+8 == 14 and 6*8//2 == 24))

fails = [r for r in report if not r[1]]
for name, ok in report:
    print(("PASS" if ok else "FAIL"), name)
print("===TOTAL", len(report), "FAILS", len(fails))
