%% Common-horizon 2D contact-release maps (MATLAB)
% Both panels use epsilon_max = 0.08. The 40% continuation is not plotted.
clear; close all; clc;

rootDir = 'H:\OneDriveTemp\D2\Research\slide6\slit snapping writing\Data and codes\Si\coarse_kink_xy_snap_map_20260717';
tabDir  = fullfile(rootDir,'tables');
figDir  = fullfile(rootDir,'figures');

%% ================= EDIT FIGURE APPEARANCE HERE / 在这里改美学 ============
cfg.fontName       = 'Arial';     % Font / 字体
cfg.axisFontSize   = 17;          % Axes and ticks / 坐标
cfg.titleFontSize  = 18;          % Panel titles / 标题
cfg.superTitleSize = 21;          % Overall title / 总标题
cfg.panelFontSize  = 24;          % a,b labels / 面板标签
cfg.legendFontSize = 11;          % Legend / 图例
cfg.annotationSize = 12;          % Text on maps / 图内文字
cfg.lineWidth      = 1.4;         % Axes / 坐标线宽
cfg.contourWidth   = 1.7;         % Contours / 等值线
cfg.epsMax         = 0.08;        % COMMON LOADING HORIZON / 共同加载上限

% Colors / 梯度颜色（在这里换）
cfg.releaseColor   = [61 120 184]/255;
cfg.closedColor    = [231 229 225]/255;
cfg.centerColor    = [250 246 234]/255;
cfg.ink            = [21 21 21]/255;
cfg.feOpen         = [36 116 181]/255;
cfg.fePartial      = [223 138 46]/255;
cfg.feClosed       = [178 58 51]/255;
cfg.switchMap      = interp1(linspace(0,1,6), ...
    [16 27 61; 36 79 120; 61 127 152; 101 169 163; 188 212 175; 234 193 106]/255, ...
    linspace(0,1,256));

%% Data
A  = readtable(fullfile(tabDir,'analytical_switch_horizon_audit_to_40pct.csv'));
FE = readtable(fullfile(tabDir,'FE_anchor_traceability.csv'),'TextType','string');
x = unique(A.physical_kink_x_mm,'sorted');
y = unique(A.physical_kink_y_mm,'sorted');
[X,Y] = meshgrid(x,y);

sw = nan(numel(y),numel(x));
cls = ones(numel(y),numel(x)); % 1 release; 2 closed in window; 3 centered
for n = 1:height(A)
    ix = find(x==A.physical_kink_x_mm(n));
    iy = find(y==A.physical_kink_y_mm(n));
    sw(iy,ix) = A.analytical_switch_epsilon(n);
    if abs(x(ix)) < 1e-12
        cls(iy,ix) = 3;
    elseif isfinite(sw(iy,ix)) && sw(iy,ix) <= cfg.epsMax
        cls(iy,ix) = 1;
    else
        cls(iy,ix) = 2;
    end
end
swWindow = sw;
swWindow(~isfinite(swWindow) | swWindow>cfg.epsMax) = NaN;

%% Figure
f = figure('Color','w','Units','pixels','Position',[80 80 1550 710]);
t = tiledlayout(f,1,2,'TileSpacing','compact','Padding','compact');
sgtitle(t,'Directional and positional control of unilateral slit release (\epsilon_{max}=0.08)', ...
    'FontName',cfg.fontName,'FontSize',cfg.superTitleSize,'FontWeight','bold');

% Panel a: categorical accessibility by the same 8% horizon
ax1 = nexttile(t,1);
imagesc(ax1,x,y,cls); axis(ax1,'xy');
colormap(ax1,[cfg.releaseColor;cfg.closedColor;cfg.centerColor]);
caxis(ax1,[0.5 3.5]); hold(ax1,'on');
xline(ax1,0,'--','Color',cfg.ink,'LineWidth',1.35);
yline(ax1,0,'-','Color',[0.72 0.72 0.72],'LineWidth',0.8);
text(ax1,-7,-18,{'closed path loses','unilateral admissibility'}, ...
    'Color','w','HorizontalAlignment','center','FontWeight','bold','FontSize',cfg.annotationSize);
text(ax1,5.2,-18,{'closed within the','common loading window'}, ...
    'Color',cfg.ink,'HorizontalAlignment','center','FontWeight','bold','FontSize',cfg.annotationSize);
text(ax1,0,19,{'centered','reference'},'Rotation',90,'Color',cfg.ink, ...
    'HorizontalAlignment','center','FontWeight','bold','FontSize',cfg.annotationSize-1);
title(ax1,'Closed-path accessibility by \epsilon=0.08');

% Panel b: analytical switch strain only when it occurs by 8%
ax2 = nexttile(t,2);
baseRGB = zeros(numel(y),numel(x),3);
for c = 1:3
    layer = cfg.closedColor(c)*ones(size(cls));
    layer(cls==3) = cfg.centerColor(c);
    baseRGB(:,:,c) = layer;
end
imagesc(ax2,x,y,baseRGB); axis(ax2,'xy'); hold(ax2,'on');
h = imagesc(ax2,x,y,swWindow);
set(h,'AlphaData',isfinite(swWindow));
colormap(ax2,cfg.switchMap); caxis(ax2,[0 cfg.epsMax]);
[C,hc] = contour(ax2,X,Y,swWindow,[0.02 0.04 0.06 0.08], ...
    'Color',cfg.ink,'LineWidth',cfg.contourWidth);
clabel(C,hc,'FontName',cfg.fontName,'FontSize',11,'Color',cfg.ink);
xline(ax2,0,'--','Color',cfg.ink,'LineWidth',1.35);
yline(ax2,0,'-','Color',[0.72 0.72 0.72],'LineWidth',0.8);
text(ax2,5.2,-18,{'no analytical release','within the common window'}, ...
    'HorizontalAlignment','center','FontWeight','bold','FontSize',cfg.annotationSize);
title(ax2,'Analytical contact-release strain within \epsilon\leq0.08');
cb = colorbar(ax2); cb.Label.String = 'Analytical release strain \epsilon_{sw}';
cb.Ticks = 0:0.02:0.08;

%% Identical Abaqus markers and labels
for ax = [ax1 ax2]
    axes(ax); %#ok<LAXES>
    for n = 1:height(FE)
        xx = FE.physical_kink_x_mm(n); yy = FE.physical_kink_y_mm(n);
        outcome = FE.objective_FE_outcome(n);
        if outcome == "tip_reopens"
            mk='p'; col=cfg.feOpen; sz=15;
        elseif contains(outcome,"mouth_flares")
            mk='^'; col=cfg.fePartial; sz=11;
        else
            mk='x'; col=cfg.feClosed; sz=13;
        end
        plot(ax,xx,yy,mk,'MarkerSize',sz,'MarkerFaceColor',col, ...
            'MarkerEdgeColor',col,'LineWidth',2);
        dy = 1.2; if FE.FE_ID(n)=="F3", dy=-2.2; end
        text(ax,xx+0.35,yy+dy,FE.FE_ID(n),'FontWeight','bold','FontSize',12);
    end
    xlim(ax,[-11.25 11.25]); ylim(ax,[-22.25 26.75]);
    xlabel(ax,'Physical kink coordinate x_k (mm)');
    ylabel(ax,'Physical kink/slit coordinate y_k (mm)');
    set(ax,'FontName',cfg.fontName,'FontSize',cfg.axisFontSize, ...
        'LineWidth',cfg.lineWidth,'FontWeight','bold','Box','on','TickDir','out');
end

text(ax1,-0.14,1.10,'a','Units','normalized','FontSize',cfg.panelFontSize,'FontWeight','bold');
text(ax2,-0.14,1.10,'b','Units','normalized','FontSize',cfg.panelFontSize,'FontWeight','bold');

annotation(f,'textbox',[0.26 0.005 0.5 0.04],'String', ...
    'All cells use the same loading horizon \epsilon_{max}=0.08; only F1--F6 are Abaqus.', ...
    'EdgeColor','none','HorizontalAlignment','center','FontName',cfg.fontName,'FontSize',11);

% Export / 输出（分辨率在这里改）
exportgraphics(f,fullfile(figDir,'02_two_dimensional_release_maps_common_eps008_matlab.png'),'Resolution',400);
exportgraphics(f,fullfile(figDir,'02_two_dimensional_release_maps_common_eps008_matlab.pdf'),'ContentType','vector');
