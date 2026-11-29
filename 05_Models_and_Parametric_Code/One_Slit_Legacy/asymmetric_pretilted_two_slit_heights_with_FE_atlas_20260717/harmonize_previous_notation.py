#!/usr/bin/env python3
"""Rewrite the derivation using notation inherited from the May/July notes."""

from __future__ import annotations

import argparse
from pathlib import Path


NOTATION_POLICY = r"""
## 0. 与前期文档一致的 notation policy

本文优先继承两份前期文档的符号：

1. `one_slit_asymmetric_single_mouth_explicit_derivation_2026_05_18_pandoc.docx`
   中的一维支路、能量和接触符号；
2. `method 7-12.docx` 中的全局点号 `P_i`、slit 点号 `R_i,S_i` 和方向符号。

因此，正文的**论文符号**采用：

| 前期 notation（本文主符号） | 当前 Python 变量/旧稿符号 | 含义 |
|---|---|---|
| `P_1^0,P_2^0,P_3^0` | `C_b,C_m,C_t` | 底端、折角、顶端中心线点 |
| `R_1,S_1,R_2` | `M_b,P_c,M_t` | 下 mouth、slit root、上 mouth |
| `i=1,2` | `j=u,l` | 上支路、下支路 |
| `q=(x,y,Theta)^T` | `(u,v,theta)` | 当前三自由度状态 |
| `lambda` | `2 epsilon` | 以半高归一化的总压缩量 |
| `X_i,Y_i` | `X_j,Z_j` | 支路当前坐标 |
| `r_i,beta_i,a_i` | `ell_j,alpha_j-beta_j0` | 长度、支路角、corner rotation increment |
| `l` | `l_H` | 有效 slit-link/转动臂 |
| `U_l,U_alpha,U_theta` | 旧稿分项能量 | 轴向、mouth rotation、slit-root rotation 能量 |
| `k_si,k_alpha i,k_H` | `k_s/s_j,kappa_alpha,kappa_theta` | 三类有效刚度 |
| `Theta` | `theta` | 总 slit opening angle |
| `c_Theta` | `g_theta` | closed contact opening reaction |

这里必须区分“继承 notation”和“替换模型”。2026-05-18 文档使用

\[
\mathbf q_4=(x,y,\theta_1,\theta_2)^T,
\qquad g(\mathbf q_4;\lambda)=0,
\]

而本次已和 Abaqus 匹配的模型是三自由度凝聚模型

\[
\mathbf q=(x,y,\Theta)^T,
\qquad \theta_1=\theta_2=\frac{\Theta}{2}.
\]

旧模型的 holonomic constraint `g=0` **不会**被额外加入当前模型，否则会改变已经完成的
calibration、bifurcation map 和 FE matching。本文继承点号、支路号、角度、能量和
contact-reaction 的 notation，同时保留当前三自由度能量本身不变。

---
"""


ANALYTICAL_REWRITE = r"""## 7. FE mirror sign 与前期解析坐标的映射

按照 `method 7-12.docx`，用

\[
\sigma_p=\pm1
\]

表示预倾斜/开口方向。它对应 Abaqus builder 的 `PRETILT_SIGN`。反射到解析局部坐标后，
参考横向支路坐标为

\[
l_x=-\sigma_p\tan\phi.
\]

所以

\[
\sigma_p=-1\Longrightarrow l_x=+\tan5^\circ
\quad\text{(opening-favoured)},
\]

\[
\sigma_p=+1\Longrightarrow l_x=-\tan5^\circ
\quad\text{(reverse-control)}.
\]

数值为

\[
|l_x|=0.08748866353,
\qquad H|l_x|=4.3744331763\ \mathrm{mm}.
\]

继承前期文档的 slit-link 符号

\[
l=l_H=0.1894283011561008.
\]

令前期文档中的内部点横坐标为 `x`。为了与当前代码的横向增量 `u` 精确对应，定义

\[
x_0=l_x-l,
\qquad
x=x_0+u.
\]

于是

\[
x+l\cos\frac{\Theta}{2}
=l_x+u+l\left(\cos\frac{\Theta}{2}-1\right),
\]

正好等于当前 Python 模型中的横向支路坐标。

---

## 8. 用前期 `x,y,theta_1,theta_2` notation 写当前三自由度运动学

沿用 2026-05-18 文档的支路编号：

- `i=1`：内部点连接到上支承；
- `i=2`：内部点连接到下支承。

归一化参考高度为

\[
h_1=1-2\rho\qquad\text{(upper)},
\]

\[
h_2=1+2\rho\qquad\text{(lower)}.
\]

这里 `h_1+h_2=2`。以前期文档的压缩变量表示

\[
\lambda=\frac{\Delta y_A}{H}=2\epsilon,
\]

当前支承总高度为

\[
\mathcal H=h_1+h_2-\lambda
=2(1-\epsilon).
\]

当前模型只有一个 slit opening coordinate：

\[
\Theta\ge0,
\qquad
\theta_1=\theta_2=\frac{\Theta}{2}.
\]

记

\[
c_i=\cos\theta_i,
\qquad
s_i=\sin\theta_i.
\]

由于当前凝聚模型中 `theta_1=theta_2`，也可写成

\[
c=\cos\frac\Theta2,
\qquad
s=\sin\frac\Theta2.
\]

完全沿用旧文档的 branch coordinates：

\[
X_1=x+lc_1,
\qquad
Y_1=\mathcal H-y-ls_1,
\]

\[
X_2=x+lc_2,
\qquad
Y_2=y-ls_2.
\]

在当前凝聚关系下

\[
X_1=X_2=x+lc.
\]

与 Python 变量的精确映射是

\[
X_1=X_2=l_x+u+l(c-1),
\]

\[
Y_1=h_1(1-\epsilon)-v-ls,
\]

\[
Y_2=h_2(1-\epsilon)+v-ls.
\]

因此前期内部点竖坐标 `y` 与当前代码 `v` 的关系是

\[
y=h_2(1-\epsilon)+v.
\]

三个主广义坐标写成

\[
\boxed{\mathbf q=(x,y,\Theta)^T}.
\]

参考构型为

\[
\lambda=0,
\qquad
x=x_0=l_x-l,
\qquad
y=h_2,
\qquad
\Theta=0.
\]

所以

\[
X_i^{(0)}=l_x,
\qquad
Y_1^{(0)}=h_1,
\qquad
Y_2^{(0)}=h_2.
\]

支路当前长度和参考长度沿用旧文档的 `r_i`：

\[
r_i=\sqrt{X_i^2+Y_i^2},
\]

\[
r_{i0}=\sqrt{l_x^2+h_i^2}.
\]

支路方向角为

\[
\beta_i=\operatorname{atan2}(Y_i,X_i),
\qquad
\beta_{i0}=\operatorname{atan2}(h_i,l_x).
\]

继承旧文档的 corner rotation increment：

\[
\boxed{
a_i=\theta_i+\beta_i-\beta_{i0}
=\frac\Theta2+\beta_i-\beta_{i0}
}.
\]

这与旧稿的

\[
\alpha_i-\beta_{i0}
\]

严格相同，因为当前 lip 方向角为 `-theta_i`，支路与 lip 的夹角为

\[
\alpha_i=\beta_i+\theta_i.
\]

---

## 9. 内部点竖坐标 `y` 与代码重分配量 `v`

折角在高度 `y_k` 处的材料分数是

\[
\varphi_m=\frac{y_k+H}{L}
=\frac12+\rho
=\frac{h_2}{2}.
\]

顶端位移为

\[
U_{T,y}=-L\epsilon=-2H\epsilon.
\]

纯仿射折角位移是

\[
U_{m,y}^{\mathrm{aff}}
=\varphi_mU_{T,y}
=-Hh_2\epsilon.
\]

真实折角位移写成

\[
U_{m,y}=U_{m,y}^{\mathrm{aff}}+Hv.
\]

所以前期 notation 中内部点相对底端的归一化当前高度是

\[
\boxed{
y=\frac{h_2H+U_{m,y}}{H}
=h_2(1-\epsilon)+v
}.
\]

上段当前几何高度为

\[
\mathcal H-y=h_1(1-\epsilon)-v,
\]

下段当前几何高度为

\[
y=h_2(1-\epsilon)+v.
\]

因此 `v` 只是旧坐标 `y` 相对于仿射位置的增量；以后正文优先使用 `y`，代码映射时才
使用 `v`。

---

## 10. 沿用 `U_l,U_alpha,U_theta` 的总能量

定义支路伸长

\[
\Delta l_i=r_i-r_{i0}.
\]

前期文档的三类能量在当前模型中为

\[
\boxed{
U_l=\frac12\sum_{i=1}^{2}k_{si}(\Delta l_i)^2
},
\]

\[
\boxed{
U_\alpha=\frac12\sum_{i=1}^{2}k_{\alpha i}a_i^2
},
\]

\[
\boxed{
U_\theta=\frac12k_H\Theta^2
}.
\]

所以

\[
\boxed{
\Pi(\lambda,x,y,\Theta)=U_l+U_\alpha+U_\theta
}.
\]

与当前 Python 参数的精确对应是

\[
k_{si}=\frac{k_s}{h_i},
\qquad
k_{\alpha i}=\kappa_\alpha,
\qquad
k_H=\kappa_\theta,
\qquad
l=l_H.
\]

数值为

\[
k_s=1,
\]

\[
k_{\alpha1}=k_{\alpha2}
=0.04366321288248944,
\]

\[
k_H=0.016070754369099924,
\]

\[
l=0.1894283011561008.
\]

这里 `k_s=1` 固定能量尺度；支路轴向刚度中的 `1/h_i` 正是 `EA/L_i` 的长度缩放。

### 对称极限

当

\[
\rho=0,
\qquad
h_1=h_2=1,
\]

上下支路在

\[
y=1-\epsilon
\]

处互为反射，当前三自由度能量严格退化到原 symmetric one-slit 模型。

---

## 11. 用 `X_i,Y_i,r_i,beta_i,a_i` 写完整一阶、二阶导数

令

\[
q_1=x,
\qquad
q_2=y,
\qquad
q_3=\Theta.
\]

以下 `a,b` 表示 `x,y,Theta` 中任意两个坐标。

### 11.1 基本坐标导数

沿用 2026-05-18 文档的 y-sign：

\[
\chi_1=-1,
\qquad
\chi_2=+1.
\]

一阶导数为

\[
X_{i,x}=1,
\qquad
X_{i,y}=0,
\qquad
X_{i,\Theta}=-\frac l2s,
\]

\[
Y_{i,x}=0,
\qquad
Y_{i,y}=\chi_i,
\qquad
Y_{i,\Theta}=-\frac l2c.
\]

非零二阶导数只有

\[
X_{i,\Theta\Theta}=-\frac l4c,
\qquad
Y_{i,\Theta\Theta}=+\frac l4s.
\]

### 11.2 支路长度 `r_i` 的导数

\[
r_{i,a}
=\frac{X_iX_{i,a}+Y_iY_{i,a}}{r_i}.
\]

\[
\boxed{
r_{i,ab}
=\frac{
X_{i,a}X_{i,b}+Y_{i,a}Y_{i,b}
+X_iX_{i,ab}+Y_iY_{i,ab}
-r_{i,a}r_{i,b}
}{r_i}
}.
\]

### 11.3 支路角 `beta_i` 的导数

由于

\[
\beta_i=\operatorname{atan2}(Y_i,X_i),
\]

一阶导数为

\[
\boxed{
\beta_{i,a}
=\frac{X_iY_{i,a}-Y_iX_{i,a}}{r_i^2}
}.
\]

二阶导数为

\[
\boxed{
\beta_{i,ab}
=\frac{
X_{i,b}Y_{i,a}+X_iY_{i,ab}
-Y_{i,b}X_{i,a}-Y_iX_{i,ab}
}{r_i^2}
-2\beta_{i,a}\frac{r_{i,b}}{r_i}
}.
\]

### 11.4 corner rotation `a_i` 的导数

\[
a_i=\frac\Theta2+\beta_i-\beta_{i0}.
\]

因此

\[
\boxed{
a_{i,a}=\frac12\delta_{a\Theta}+\beta_{i,a}
},
\]

\[
\boxed{
a_{i,ab}=\beta_{i,ab}
}.
\]

### 11.5 总能量的梯度和 Hessian

\[
\boxed{
\Pi_{,a}
=\sum_{i=1}^{2}
\left[
k_{si}\Delta l_i r_{i,a}
+k_{\alpha i}a_i a_{i,a}
\right]
+k_H\Theta\delta_{a\Theta}
}.
\]

\[
\boxed{
\begin{aligned}
\Pi_{,ab}={}&
\sum_{i=1}^{2}k_{si}
\left(r_{i,a}r_{i,b}+\Delta l_i r_{i,ab}\right)\\
&+\sum_{i=1}^{2}k_{\alpha i}
\left(a_{i,a}a_{i,b}+a_i a_{i,ab}\right)\\
&+k_H\delta_{a\Theta}\delta_{b\Theta}.
\end{aligned}
}.
\]

这就是当前模型在前期 notation 下的完整连续一阶、二阶导数。

---

## 12. closed branch 的显式公式

在 closed branch 上

\[
\Theta=0,
\qquad
c=1,
\qquad
s=0.
\]

于是

\[
X_i=x+l,
\]

\[
Y_1=\mathcal H-y,
\qquad
Y_2=y,
\]

\[
r_i=\sqrt{X_i^2+Y_i^2},
\qquad
\beta_i=\operatorname{atan2}(Y_i,X_i),
\]

\[
a_i=\beta_i-\beta_{i0}.
\]

一阶几何导数为

\[
r_{i,x}=\frac{X_i}{r_i},
\qquad
r_{i,y}=\chi_i\frac{Y_i}{r_i},
\qquad
r_{i,\Theta}=-\frac{lY_i}{2r_i},
\]

\[
\beta_{i,x}=-\frac{Y_i}{r_i^2},
\qquad
\beta_{i,y}=\chi_i\frac{X_i}{r_i^2},
\qquad
\beta_{i,\Theta}=-\frac{lX_i}{2r_i^2},
\]

\[
a_{i,\Theta}
=\frac12-\frac{lX_i}{2r_i^2}.
\]

closed branch 的两个平衡方程为

\[
\boxed{
\Pi_{,x}
=\sum_{i=1}^{2}
\left[
k_{si}\Delta l_i\frac{X_i}{r_i}
-k_{\alpha i}a_i\frac{Y_i}{r_i^2}
\right]=0
},
\]

\[
\boxed{
\Pi_{,y}
=\sum_{i=1}^{2}\chi_i
\left[
k_{si}\Delta l_i\frac{Y_i}{r_i}
+k_{\alpha i}a_i\frac{X_i}{r_i^2}
\right]=0
}.
\]

沿用前期文档的 opening reaction 符号，定义

\[
\boxed{
c_\Theta
=\Pi_{,\Theta}\big|_{\Theta=0}
}.
\]

其显式式子是

\[
\boxed{
c_\Theta
=\sum_{i=1}^{2}
\left[
-\frac12k_{si}l\Delta l_i\frac{Y_i}{r_i}
+k_{\alpha i}a_i
\left(
\frac12-\frac{lX_i}{2r_i^2}
\right)
\right]
}.
\]

这正是原图中代码量 `g_theta=0` 的论文 notation 版本。

---

## 13. unilateral contact：使用 `Theta` 与 `c_Theta`

物理约束为

\[
\Theta\ge0.
\]

写成 `-Theta<=0`。以 `c_Theta` 作为非负接触反力，拉格朗日函数为

\[
\mathscr L=\Pi-c_\Theta\Theta.
\]

KKT 条件为

\[
\Pi_{,x}=0,
\qquad
\Pi_{,y}=0,
\]

\[
\Pi_{,\Theta}-c_\Theta=0,
\]

\[
\Theta\ge0,
\qquad
c_\Theta\ge0,
\qquad
c_\Theta\Theta=0.
\]

### Closed active set

\[
\Theta=0,
\qquad
\Pi_{,x}=0,
\qquad
\Pi_{,y}=0,
\qquad
c_\Theta=\Pi_{,\Theta}\ge0.
\]

### Open active set

\[
\Theta>0,
\qquad
\Pi_{,x}=0,
\qquad
\Pi_{,y}=0,
\qquad
\Pi_{,\Theta}=0.
\]

在 2026-05-18 四自由度模型中，`c_Theta` 要在 `g=0` 的切空间内投影得到；当前
三自由度模型没有额外 `g=0`，所以 opening reaction 就是直接偏导 `Pi_,Theta`。
两者 notation 相同，但不能混用残量系统。

---

## 14. 稳定性判据

closed branch 允许的自由微扰是 `(delta x,delta y)`，所以

\[
\mathbf K_c=
\begin{bmatrix}
\Pi_{,xx}&\Pi_{,xy}\\
\Pi_{,yx}&\Pi_{,yy}
\end{bmatrix}.
\]

局部稳定要求

\[
\lambda_{\min}(\mathbf K_c)>0.
\]

open branch 使用

\[
\mathbf K_o=
\begin{bmatrix}
\Pi_{,xx}&\Pi_{,xy}&\Pi_{,x\Theta}\\
\Pi_{,yx}&\Pi_{,yy}&\Pi_{,y\Theta}\\
\Pi_{,\Theta x}&\Pi_{,\Theta y}&\Pi_{,\Theta\Theta}
\end{bmatrix},
\]

并要求

\[
\lambda_{\min}(\mathbf K_o)>0.
\]

root atlas 中

\[
\text{physical}=\text{stable}\land\text{admissible}.
\]

“存在稳定根”仍不等于“从松弛初态可达”；可达性由 continuation 单独判定。

---

## 15. symmetric FE 三事件 calibration 的前期 notation 写法

本次非对称研究没有重新拟合刚度。参数仍来自 symmetric one-slit FE 三事件校准。

### 15.1 `k_alpha`：closed buckling event

在 symmetric 基准中

\[
\rho=0,
\qquad
l_x=0,
\qquad
h_1=h_2=1.
\]

参考内部横坐标是

\[
x_0=-l.
\]

未偏转 closed state 为

\[
x=x_0,
\qquad
y=1-\epsilon,
\qquad
\Theta=0,
\]

此时支路坐标 `X_i=x+l=0`。横向 Hessian 为

\[
\Pi_{,xx}
=-\frac{2k_s\epsilon}{1-\epsilon}
+\frac{2k_\alpha}{(1-\epsilon)^2}.
\]

在 FE buckling event

\[
\epsilon_b=0.0457569074631
\]

令其为零：

\[
k_\alpha=k_s\epsilon_b(1-\epsilon_b).
\]

得到

\[
\boxed{k_\alpha=0.04366321288248944}.
\]

### 15.2 `l`：forward opening event

FE opening event 为

\[
\epsilon_o=0.0640947723389.
\]

在 symmetric buckled closed branch 上同时满足

\[
\Pi_{,x}=0,
\qquad
c_\Theta=0.
\]

消去共同项得到

\[
\boxed{x_o=0}.
\]

由于 `x_0=-l`，这与代码 notation 中

\[
u_o=x_o-x_0=l
\]

完全相同。令

\[
Y_o=1-\epsilon_o,
\qquad
r_o=\sqrt{l^2+Y_o^2},
\]

\[
a_o=\operatorname{atan2}(Y_o,l)-\frac\pi2,
\]

则标量方程是

\[
\boxed{
k_s(r_o-1)\frac{l}{r_o}
-k_\alpha a_o\frac{Y_o}{r_o^2}=0
}.
\]

数值解为

\[
\boxed{l=0.1894283011561008}.
\]

### 15.3 `k_H`：unloading snap-close event

在 `Theta=0` 时

\[
\frac{\partial U_\theta}{\partial\Theta}
=k_H\Theta=0.
\]

所以 forward condition `c_Theta=0` 不含 `k_H`。固定 `k_alpha,l` 后，用

\[
\epsilon_c=0.0537374210358
\]

匹配 open branch 的极限点：

\[
\Pi_{,x}=0,
\qquad
\Pi_{,\Theta}=0,
\qquad
\lambda_{\min}(\mathbf K_o)=0.
\]

得到

\[
\boxed{k_H=0.016070754369099924}.
\]

---

## 16. 代码数值微分与 notation 映射

解析主坐标是

\[
\mathbf q=(x,y,\Theta)^T,
\]

代码使用

\[
\mathbf q_{\mathrm{code}}=(u,v,\theta)^T.
\]

两者在固定 `epsilon` 下是仿射映射：

\[
x=x_0+u,
\qquad
y=h_2(1-\epsilon)+v,
\qquad
\Theta=\theta.
\]

所以

\[
\frac\partial{\partial x}=\frac\partial{\partial u},
\qquad
\frac\partial{\partial y}=\frac\partial{\partial v},
\qquad
\frac\partial{\partial\Theta}=\frac\partial{\partial\theta}.
\]

中心差分梯度使用

\[
h_a=10^{-6},
\]

\[
\Pi_{,a}\approx
\frac{\Pi(\mathbf q+h_a\mathbf e_a)-
\Pi(\mathbf q-h_a\mathbf e_a)}{2h_a}.
\]

Hessian 外层步长为

\[
h_K=2\times10^{-5},
\]

并最终对称化。闭式导数审计的最大梯度差为 `5.8e-12`，最大 Hessian 元素差为
`2.2e-7`。

---

## 17. continuation、opening event 与 complete root inventory

计算仍以工程应变 `epsilon` 作为绘图横轴：

\[
\epsilon_i\in[0,0.10],
\qquad
N=501,
\qquad
\Delta\epsilon=0.0002.
\]

若使用前期压缩变量，则

\[
\lambda_i=2\epsilon_i.
\]

closed 阶段求

\[
(\Pi_{,x},\Pi_{,y})=(0,0),
\qquad
\Theta=0.
\]

当相邻步满足

\[
c_{\Theta,i}\ge0,
\qquad
c_{\Theta,i+1}<0,
\]

opening event 用线性插值：

\[
\boxed{
\epsilon_o
=\epsilon_i-c_{\Theta,i}
\frac{\epsilon_{i+1}-\epsilon_i}
{c_{\Theta,i+1}-c_{\Theta,i}}
}.
\]

事件后求

\[
(\Pi_{,x},\Pi_{,y},\Pi_{,\Theta})=(0,0,0),
\qquad
\Theta>0.
\]

complete root atlas 在 101 个应变值上使用多组 `(x,y,Theta)` seeds 求根。本次两高度、
两方向合计保留 1326 个去重平衡根记录。

---

## 18. Abaqus 观测量到 `x,y,Theta` 的映射

代码横向 proxy 为

\[
u_{FE}
=-\frac{x_{mouth}(t)-x_{mouth}(0)}{H}.
\]

因此前期主坐标为

\[
\boxed{x_{FE}=x_0+u_{FE}}.
\]

折角竖向重分配 proxy 为

\[
v_{FE}
=\frac{U_{M,y}-\varphi_mU_{T,y}}{H}.
\]

所以

\[
\boxed{
y_{FE}=h_2(1-\epsilon)+v_{FE}
}.
\]

slit-tip 当前竖向间距为

\[
G_y(t)=y_{tip}^{upper}(t)-y_{tip}^{lower}(t),
\]

净开口为

\[
o_y(t)=G_y(t)-G_y(0).
\]

总 opening angle 的 FE proxy 为

\[
\boxed{
\Theta_{FE}^{proxy}=\frac{o_y(t)}{D}
}.
\]

developed-opening event 定义为

\[
\Theta_{FE}^{proxy}>0.05.
\]

它与解析 `Theta` 只有小转角量纲对应关系；事件和 active-set 分支选择仍是主要匹配量。

---

## 19. Abaqus 材料与载荷变量

FE 使用近不可压缩 neo-Hookean 材料：

\[
E=0.78,
\qquad
\nu=0.49.
\]

\[
G=\frac{E}{2(1+\nu)}=0.2617449664,
\]

\[
K=\frac{E}{3(1-2\nu)}=13.0.
\]

\[
C_{10}=\frac G2=0.1308724832,
\qquad
D_1=\frac2K=0.1538461538.
\]

顶端循环位移为

\[
U_{T,y}(t)=-8A(t)\ \mathrm{mm},
\]

\[
A(0)=0,
\qquad
A(12\ \mathrm{s})=1,
\qquad
A(24\ \mathrm{s})=0.
\]

其余单元、接触、质量缩放和准静态审计设置保持不变。

---

## 20. 前期 notation、本文数学符号与代码变量对照

| Python/Abaqus 变量 | 本文主符号 | 前期来源/含义 |
|---|---|---|
| `L` | `L` | 总高，100 mm |
| `W` | `W` | 恒定法向宽度，12.5 mm |
| `KINK_Y_RATIO` | `rho` | 新增非对称高度比 `y_k/L` |
| `PRETILT_SIGN` | `sigma_p` | `method 7-12` 的开口/镜像方向符号 |
| `cb,cm,ct` | `P_1^0,P_2^0,P_3^0` | `method 7-12` 的三个 port/中心线点 |
| `mouth_bot/cap_mid/mouth_top` | `R_1,S_1,R_2` | 单 slit 下 mouth、root、上 mouth |
| `upper_span` | `h_1` | 上支路参考高度 |
| `lower_span` | `h_2` | 下支路参考高度 |
| `2*epsilon` | `lambda` | 前期归一化压缩量 |
| `u` | `x-x_0` | 内部点横坐标增量 |
| `v` | `y-h_2(1-epsilon)` | 内部点相对仿射位置的竖向增量 |
| `theta` | `Theta` | 总 slit opening angle |
| `theta/2` | `theta_1=theta_2` | 两个凝聚 lip rotation |
| `lH` | `l` | 有效 slit-link/转动臂 |
| code `x,z` | `X_i,Y_i` | 上/下支路当前坐标 |
| `ell/ell0` | `r_i,r_i0` | 当前/参考支路长度 |
| `alpha-beta0` | `a_i` | corner rotation increment |
| `ks/span_i` | `k_si` | 支路轴向刚度 |
| `ka` | `k_alpha i` | mouth/corner rotation stiffness |
| `kt` | `k_H` | slit-root/opening stiffness |
| `g_theta` | `c_Theta` | closed opening reaction |
| `min_eig` | `lambda_min(K)` | active stiffness 最小特征值 |

代码文件名、Abaqus set 名和 CSV 字段不改名，以保证已有 ODB、timeseries 和 figure
完全可复现；论文公式、图注和方法文字优先使用本表第二列。

---

## 21. 适用范围以及与旧四自由度模型的关系

1. 当前模型是由 symmetric FE 三事件校准的三自由度有效能量，不是二维
   neo-Hookean 连续体的严格梁积分。
2. `l,k_alpha i,k_H` 已吸收 slit 局部柔度及部分全局弯曲柔度；不得再次叠加同一来源的
   弹簧能量。
3. slit 上移只改变 `h_1,h_2` 以及平衡得到的 `y`，没有针对新 FE 曲线重新拟合。
4. 前期四自由度单-mouth 模型的
   `q_4=(x,y,theta_1,theta_2)^T`、`g(q_4;lambda)=0`、Lagrange multiplier `mu`
   仍是独立的高维 formulation。当前模型只继承其 variable notation，不额外施加 `g=0`。
5. Abaqus 的真实接触和 `opening/depth` proxy 不会与单一解析角 `Theta` 点对点相同；
   active-set 分支和 event strain 是首要验证量。
"""


def harmonize(source: str) -> str:
    marker = "## 7. FE 几何符号"
    if marker not in source:
        raise ValueError("Could not find analytical rewrite marker")
    prefix = source.split(marker, 1)[0]

    # Global centerline-point notation from method 7-12.docx.
    prefix = prefix.replace(r"\mathbf C_b", r"\mathbf P_1^0")
    prefix = prefix.replace(r"\mathbf C_m", r"\mathbf P_2^0")
    prefix = prefix.replace(r"\mathbf C_t", r"\mathbf P_3^0")
    prefix = prefix.replace("`C_b,C_m,C_t`", "`P_1^0,P_2^0,P_3^0`")
    prefix = prefix.replace(
        "解析参数 `l_H` 是 symmetric FE 校准得到的**有效转动臂**",
        "解析参数 `l`（代码变量 `l_H`）是 symmetric FE 校准得到的**有效转动臂**",
    )

    # Reserve chi_i for the branch y-sign used by the May 18 derivation.
    prefix = prefix.replace(r"\chi", r"\sigma_p")

    span_marker = "物理跨度与中心线弦长分别为"
    vector_alias = r"""
与 `method 7-12.docx` 的 reference beam vector 对应，本文取

\[
\mathbf v_1^0=\mathbf d_u=\mathbf P_3^0-\mathbf P_2^0
\qquad\text{(upper)},
\]

\[
\mathbf v_2^0=\mathbf d_l=\mathbf P_2^0-\mathbf P_1^0
\qquad\text{(lower)}.
\]

因此 `d_u,d_l` 只作为 Abaqus builder 的代码别名保留。

"""
    if span_marker not in prefix:
        raise ValueError("Could not find centerline span marker")
    prefix = prefix.replace(span_marker, vector_alias + span_marker, 1)

    section_one = "## 1. 全局尺寸、符号和归一化"
    if section_one not in prefix:
        raise ValueError("Could not find section 1")
    prefix = prefix.replace(section_one, NOTATION_POLICY + "\n" + section_one, 1)

    # Add the old one-slit R/S names without deleting exact builder point names.
    slit_heading = "## 6. slit mouth、直唇和圆端的每个点\n"
    slit_alias = r"""

沿用 `method 7-12.docx` 的单 slit 点号，定义

\[
\mathbf R_1=\mathbf M_b,
\qquad
\mathbf S_1=\mathbf P_c,
\qquad
\mathbf R_2=\mathbf M_t.
\]

即 `R_1` 是下 mouth，`R_2` 是上 mouth，`S_1` 是圆端 slit root。`M_b,M_t,P_c`
仅作为 Abaqus builder 的代码别名继续保留。
"""
    if slit_heading not in prefix:
        raise ValueError("Could not find slit geometry heading")
    prefix = prefix.replace(slit_heading, slit_heading + slit_alias + "\n", 1)

    return prefix.rstrip() + "\n\n---\n\n" + ANALYTICAL_REWRITE.rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    text = args.source.read_text(encoding="utf-8-sig")
    result = harmonize(text)
    args.target.write_text(result, encoding="utf-8", newline="\n")
    print(args.target)
    print(f"lines={result.count(chr(10))} characters={len(result)}")


if __name__ == "__main__":
    main()
