%% Evidence-aware kink-position / slit-release map
% This is the editable MATLAB counterpart of the revised evidence-aware map.
% IMPORTANT: panel a is a REDUCED ACTIVE-SET RELEASE map. It is not by itself
% an objective slit-tip-opening map. Only markers F1--F6 are Abaqus evidence.

clear; close all; clc;
thisFile = mfilename('fullpath');
rootDir = fileparts(thisFile);
tableDir = fullfile(rootDir,'tables');
figureDir = fullfile(rootDir,'figures');
if ~exist(figureDir,'dir'); mkdir(figureDir); end

%% ================= EDIT FIGURE STYLE HERE / 图形参数在这里改 =============
cfg.fontName       = 'Arial';       % 字体
cfg.axisFontSize   = 12;            % 坐标轴字体
cfg.titleFontSize  = 13;            % panel title 字体
cfg.superTitleSize = 16;            % 总标题字体
cfg.panelFontSize  = 18;            % a, b 字体
cfg.legendFontSize = 9;             % legend 字体
cfg.lineWidth      = 2.0;           % 主曲线线宽
cfg.axisLineWidth  = 1.1;
cfg.interpreter    = 'tex';         % 'tex', 'latex', or 'none'

% ----- Aesthetic gradient / categorical palette: edit RGB here -----------
cfg.c.releaseFE    = [56 108 176]/255;   % blue: analytical release by 8%
cfg.c.releaseLate  = [229 172 66]/255;   % gold: analytical release after 8%
cfg.c.noRelease040 = [232 230 226]/255;  % warm gray: no release found to 40%
cfg.c.unclassified = [250 245 232]/255;  % pale cream: x_k=0, unclassified
cfg.c.openFE       = [31 120 180]/255;   % Abaqus objective tip reopening
cfg.c.partialFE    = [225 138 44]/255;   % Abaqus mouth flare, tip closed
cfg.c.closedFE     = [178 58 51]/255;    % Abaqus closed
cfg.c.ink          = [32 32 32]/255;
cfg.c.grid         = [184 184 184]/255;

%% Data
audit = readtable(fullfile(tableDir,'analytical_switch_horizon_audit_to_40pct.csv'), ...
    'TextType','string');
fe = readtable(fullfile(tableDir,'FE_anchor_traceability.csv'), ...
    'TextType','string');
heightFile = fullfile('C:\Users\Dell\Documents\Codex\2026-07-17\nature-level', ...
    'outputs','slit_upward_nonopening_transition_20260717','tables', ...
    'analytical_upward_sweep.csv');
height = readtable(heightFile,'TextType','string');

xValues = unique(audit.physical_kink_x_mm,'sorted');
yValues = unique(audit.physical_kink_y_mm,'sorted');
Z = nan(numel(yValues),numel(xValues));

% codes: 0 release <= 0.08; 1 release in (0.08,0.40];
%        2 no analytical release through 0.40; 3 x_k=0 unclassified.
for i = 1:size(audit,1)
    ix = find(abs(xValues-audit.physical_kink_x_mm(i))<1e-9,1);
    iy = find(abs(yValues-audit.physical_kink_y_mm(i))<1e-9,1);
    c = audit.horizon_class(i);
    if c == "release_within_FE_window_le_0p08"
        Z(iy,ix) = 0;
    elseif c == "release_only_in_analytical_extrapolation_0p08_to_0p40"
        Z(iy,ix) = 1;
    elseif c == "no_analytical_release_found_through_0p40"
        Z(iy,ix) = 2;
    else
        Z(iy,ix) = 3;
    end
end

%% Figure and layout
fig = figure('Color','w','Units','centimeters','Position',[2 2 36 16.8]);
t = tiledlayout(fig,1,2,'TileSpacing','compact','Padding','compact');
title(t,'Directional and positional gates for objective slit release', ...
    'FontName',cfg.fontName,'FontSize',cfg.superTitleSize,'FontWeight','bold', ...
    'Interpreter',cfg.interpreter);

%% Panel a: analytical release horizon
ax1 = nexttile(t,1); hold(ax1,'on');
xe = cellEdges(xValues); ye = cellEdges(yValues);
Zpad = nan(numel(yValues)+1,numel(xValues)+1);
Zpad(1:end-1,1:end-1) = Z;
Zpad(end,1:end-1) = Z(end,:);
Zpad(1:end-1,end) = Z(:,end);
Zpad(end,end) = Z(end,end);
surface(ax1,xe,ye,zeros(size(Zpad)),Zpad,'FaceColor','flat','EdgeColor','none');
view(ax1,2);
colormap(ax1,[cfg.c.releaseFE; cfg.c.releaseLate; cfg.c.noRelease040; cfg.c.unclassified]);
clim(ax1,[-0.5 3.5]);
xline(ax1,0,'--','Color',cfg.c.ink,'LineWidth',1.2);
yline(ax1,0,'-','Color',cfg.c.grid,'LineWidth',0.8);

for i = 1:size(fe,1)
    x = fe.physical_kink_x_mm(i); y = fe.physical_kink_y_mm(i);
    out = fe.objective_FE_outcome(i);
    if out == "tip_reopens"
        scatter(ax1,x,y,150,'p','filled','MarkerFaceColor',cfg.c.openFE, ...
            'MarkerEdgeColor','w','LineWidth',0.9);
    elseif contains(out,"mouth_flares")
        scatter(ax1,x,y,105,'^','filled','MarkerFaceColor',cfg.c.partialFE, ...
            'MarkerEdgeColor','w','LineWidth',0.9);
    else
        scatter(ax1,x,y,105,'x','MarkerEdgeColor',cfg.c.closedFE,'LineWidth',2.3);
    end
    dy = 1.2;
    if fe.FE_ID(i)=="F3"; dy=-1.4; end
    if fe.FE_ID(i)=="F4"; dy=1.05; end
    text(ax1,x+0.35,y+dy,fe.FE_ID(i),'FontWeight','bold','FontSize',9, ...
        'FontName',cfg.fontName,'Color',cfg.c.ink);
end

text(ax1,-9.9,-18,{'left-buckling branch','can reach release'}, ...
    'Color','w','FontWeight','bold','VerticalAlignment','bottom');
text(ax1,2.1,-18,{'no analytical release found','through \epsilon = 0.40'}, ...
    'Color',cfg.c.ink,'FontWeight','bold','VerticalAlignment','bottom');
text(ax1,0.12,25.5,'x_k = 0: unclassified reference','FontSize',9, ...
    'VerticalAlignment','top');
xlim(ax1,[-11.25 11.25]); ylim(ax1,[-22.25 26.75]);
xlabel(ax1,'Physical kink coordinate x_k (mm)');
ylabel(ax1,'Physical kink/slit coordinate y_k (mm)');
title(ax1,{"Reduced active-set release horizon", ...
    "(not an objective opening map)"},'FontWeight','bold');

% Dummy patches make an explicit categorical legend.
hA(1)=patch(ax1,nan,nan,cfg.c.releaseFE,'EdgeColor','none');
hA(2)=patch(ax1,nan,nan,cfg.c.releaseLate,'EdgeColor','none');
hA(3)=patch(ax1,nan,nan,cfg.c.noRelease040,'EdgeColor',[0.65 0.64 0.62]);
hA(4)=patch(ax1,nan,nan,cfg.c.unclassified,'EdgeColor',[0.65 0.64 0.62]);
lg1=legend(ax1,hA,{'\epsilon_{sw} \leq 0.08', ...
    '0.08 < \epsilon_{sw} \leq 0.40', ...
    'no analytical release found to \epsilon = 0.40', ...
    'x_k = 0 excluded from phase classification'}, ...
    'Location','southoutside','NumColumns',2,'Box','off');
lg1.FontSize=cfg.legendFontSize;

%% Panel b: exact y_k sweep for calibrated kink-left geometry
ax2 = nexttile(t,2); hold(ax2,'on');
ok = ~isnan(height.analytical_active_set_switch_epsilon) & height.kink_slit_y_mm<=25;

% pale gold area = above the actual FE loading horizon
patch(ax2,[0 25.5 25.5 0],[0.08 0.08 0.11 0.11],cfg.c.releaseLate, ...
    'FaceAlpha',0.16,'EdgeColor','none');
hModel=plot(ax2,height.kink_slit_y_mm(ok), ...
    height.analytical_active_set_switch_epsilon(ok),'-', ...
    'Color',cfg.c.ink,'LineWidth',cfg.lineWidth);
yline(ax2,0.08,'--','Abaqus loading horizon','Color',cfg.c.ink, ...
    'LineWidth',1.2,'LabelHorizontalAlignment','left');

left = fe.physical_kink_x_mm<0;
for i=find(left)'
    x=fe.physical_kink_y_mm(i);
    y=fe.objective_event_epsilon_or_horizon(i);
    out=fe.objective_FE_outcome(i);
    if out=="tip_reopens"
        scatter(ax2,x,y,165,'p','filled','MarkerFaceColor',cfg.c.openFE, ...
            'MarkerEdgeColor','w','LineWidth',0.9);
        dy=0.002;
    elseif contains(out,"mouth_flares")
        scatter(ax2,x,y,110,'^','filled','MarkerFaceColor',cfg.c.partialFE, ...
            'MarkerEdgeColor','w','LineWidth',0.9);
        dy=-0.0046;
    else
        scatter(ax2,x,y,105,'x','MarkerEdgeColor',cfg.c.closedFE,'LineWidth',2.3);
        dy=-0.0046;
    end
    text(ax2,x+0.55,y+dy,fe.FE_ID(i),'FontWeight','bold','FontSize',9);
end

text(ax2,13.1,0.101,{'F3: analytical release proxy is crossed,', ...
    'but the FE tip remains closed'}, ...
    'FontSize',9,'VerticalAlignment','middle');
annotation(fig,'textarrow',[0.875 0.82],[0.72 0.56],'String','');
text(ax2,15.3,0.0675,'F4: all sampled lip pairs remain closed','FontSize',9);

xlim(ax2,[0 25.5]); ylim(ax2,[0.03 0.11]);
xlabel(ax2,'Upward kink/slit translation y_k (mm)');
ylabel(ax2,'Strain \epsilon');
title(ax2,'Height tunes the release threshold after x_k<0 selects the branch', ...
    'FontWeight','bold');
grid(ax2,'on');

hOpen=scatter(ax2,nan,nan,120,'p','filled','MarkerFaceColor',cfg.c.openFE,'MarkerEdgeColor','w');
hPart=scatter(ax2,nan,nan,80,'^','filled','MarkerFaceColor',cfg.c.partialFE,'MarkerEdgeColor','w');
hClosed=scatter(ax2,nan,nan,80,'x','MarkerEdgeColor',cfg.c.closedFE,'LineWidth',2.1);
lg2=legend(ax2,[hModel hOpen hPart hClosed],{ ...
    'reduced active-set prediction','objective FE tip reopening', ...
    'FE mouth flare; tip closed','FE closed through loading horizon'}, ...
    'Location','northwest','Box','off');
lg2.FontSize=cfg.legendFontSize;

%% Common axes and panel labels
set([ax1 ax2],'FontName',cfg.fontName,'FontSize',cfg.axisFontSize, ...
    'LineWidth',cfg.axisLineWidth,'TickDir','out','Layer','top', ...
    'TitleFontSizeMultiplier',1,'LabelFontSizeMultiplier',1);
text(ax1,-0.12,1.09,'a','Units','normalized','FontSize',cfg.panelFontSize, ...
    'FontWeight','bold','VerticalAlignment','top');
text(ax2,-0.12,1.09,'b','Units','normalized','FontSize',cfg.panelFontSize, ...
    'FontWeight','bold','VerticalAlignment','top');

annotation(fig,'textbox',[0.15 0.005 0.70 0.035], ...
    'String',['Colored cells are reduced-model classifications, not Abaqus simulations. ' ...
    'Only F1--F6 are FE anchors; analytical results beyond 8% strain are unvalidated extrapolations.'], ...
    'EdgeColor','none','HorizontalAlignment','center','FontName',cfg.fontName, ...
    'FontSize',10,'FitBoxToText','off');

exportgraphics(fig,fullfile(figureDir,'01_evidence_aware_directional_positional_release_map_matlab.png'), ...
    'Resolution',400,'BackgroundColor','white');
exportgraphics(fig,fullfile(figureDir,'01_evidence_aware_directional_positional_release_map_matlab.pdf'), ...
    'ContentType','vector','BackgroundColor','white');

%% Local helper
function e=cellEdges(v)
v=v(:)'; m=0.5*(v(1:end-1)+v(2:end));
e=[v(1)-(m(1)-v(1)),m,v(end)+(v(end)-m(end))];
end
