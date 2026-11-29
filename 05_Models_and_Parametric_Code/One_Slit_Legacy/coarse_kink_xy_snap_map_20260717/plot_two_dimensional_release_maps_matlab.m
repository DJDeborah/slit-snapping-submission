%% Two genuinely 2D kink-position maps
% Panel a: finite-horizon analytical accessibility.
% Panel b: 2D analytical active-set switch strain epsilon_sw.
% Only F1--F6 are Abaqus simulations.

clear; close all; clc;
rootDir = fileparts(mfilename('fullpath'));
tableDir = fullfile(rootDir,'tables');
figureDir = fullfile(rootDir,'figures');
if ~exist(figureDir,'dir'); mkdir(figureDir); end

%% =============== EDIT STYLE HERE / 字体、字号、颜色在这里改 ===============
cfg.fontName      = 'Arial';
cfg.axisFontSize  = 17;
cfg.titleFontSize = 18;
cfg.superTitleSize= 21;
cfg.panelFontSize = 24;
cfg.legendFontSize= 11;
cfg.axisLineWidth = 1.4;
cfg.contourWidth  = 1.7;
cfg.interpreter   = 'tex';

cfg.c.ink          = [21 21 21]/255;
cfg.c.grid         = [184 184 184]/255;
cfg.c.release008   = [61 120 184]/255;
cfg.c.delayed      = [230 175 69]/255;
cfg.c.noSwitch     = [231 229 225]/255;
cfg.c.unclassified = [250 246 234]/255;
cfg.c.feOpen       = [36 116 181]/255;
cfg.c.fePartial    = [223 138 46]/255;
cfg.c.feClosed     = [178 58 51]/255;

% Midnight -> Atlantic blue -> sage -> sand gold gradient.
anchor = [16 27 61; 36 79 120; 61 127 152; 101 169 163; 188 212 175; 234 193 106]/255;
cfg.switchMap = interpolateMap(anchor,256);

%% Data
audit = readtable(fullfile(tableDir,'analytical_switch_horizon_audit_to_40pct.csv'), ...
    'TextType','string');
fe = readtable(fullfile(tableDir,'FE_anchor_traceability.csv'),'TextType','string');
xValues = unique(audit.physical_kink_x_mm,'sorted');
yValues = unique(audit.physical_kink_y_mm,'sorted');
classZ = nan(numel(yValues),numel(xValues));
switchZ = nan(size(classZ));

for i=1:size(audit,1)
    ix=find(abs(xValues-audit.physical_kink_x_mm(i))<1e-9,1);
    iy=find(abs(yValues-audit.physical_kink_y_mm(i))<1e-9,1);
    c=audit.horizon_class(i);
    if c=="release_within_FE_window_le_0p08"
        classZ(iy,ix)=0;
    elseif c=="release_only_in_analytical_extrapolation_0p08_to_0p40"
        classZ(iy,ix)=1;
    elseif c=="no_analytical_release_found_through_0p40"
        classZ(iy,ix)=2;
    else
        classZ(iy,ix)=3;
    end
    switchZ(iy,ix)=audit.analytical_switch_epsilon(i);
end

xe=cellEdges(xValues); ye=cellEdges(yValues);
classPad=padFaces(classZ);
switchPad=padFaces(switchZ);

%% Figure
fig=figure('Color','w','Units','centimeters','Position',[2 2 39.5 18.0]);
t=tiledlayout(fig,1,2,'TileSpacing','compact','Padding','compact');
title(t,'Directional and positional control of unilateral slit release', ...
    'FontName',cfg.fontName,'FontSize',cfg.superTitleSize,'FontWeight','bold');

%% Panel a: 2D categorical horizon map
ax1=nexttile(t,1); hold(ax1,'on');
surface(ax1,xe,ye,zeros(size(classPad)),classPad,'FaceColor','flat','EdgeColor','none');
view(ax1,2);
colormap(ax1,[cfg.c.release008;cfg.c.delayed;cfg.c.noSwitch;cfg.c.unclassified]);
caxis(ax1,[-0.5 3.5]);
xline(ax1,0,'--','Color',cfg.c.ink,'LineWidth',1.35);
yline(ax1,0,'-','Color',cfg.c.grid,'LineWidth',0.8);
text(ax1,-10.5,-18.3,{'release accessible','within 8% strain'}, ...
    'Color','w','FontWeight','bold');
text(ax1,5.5,-18.3,{'no release found','to 40% strain'}, ...
    'Color',cfg.c.ink,'FontWeight','bold','HorizontalAlignment','center');
text(ax1,0.22,25.4,'x_k=0: unclassified','FontSize',12,'FontWeight','bold', ...
    'VerticalAlignment','top');
title(ax1,'Finite-horizon release accessibility');

%% Panel b: 2D continuous epsilon_sw map
ax2=nexttile(t,2); hold(ax2,'on');
ax2.Color=cfg.c.noSwitch;
surface(ax2,xe,ye,zeros(size(switchPad)),switchPad,'FaceColor','flat','EdgeColor','none');
view(ax2,2);
colormap(ax2,cfg.switchMap); caxis(ax2,[0 0.11]);
[C,hc]=contour(ax2,xValues,yValues,switchZ,[0.02 0.04 0.06 0.08 0.10], ...
    'Color',cfg.c.ink,'LineWidth',cfg.contourWidth);
clabel(C,hc,'FontName',cfg.fontName,'FontSize',11,'Color',cfg.c.ink);
xline(ax2,0,'--','Color',cfg.c.ink,'LineWidth',1.35);
yline(ax2,0,'-','Color',cfg.c.grid,'LineWidth',0.8);
text(ax2,5.5,-18.3,{'no release found','to 40% strain'}, ...
    'Color',cfg.c.ink,'FontWeight','bold','HorizontalAlignment','center');
title(ax2,'Analytical contact-release strain \epsilon_{sw}');
cb=colorbar(ax2);
cb.Label.String='Analytical release strain \epsilon_{sw}';
cb.Label.FontWeight='bold';
cb.Ticks=0:0.02:0.10;

%% Abaqus anchors on both maps
for ax=[ax1 ax2]
    for i=1:size(fe,1)
        xx=fe.physical_kink_x_mm(i); yy=fe.physical_kink_y_mm(i);
        out=fe.objective_FE_outcome(i);
        if out=="tip_reopens"
            scatter(ax,xx,yy,210,'p','filled','MarkerFaceColor',cfg.c.feOpen, ...
                'MarkerEdgeColor','w','LineWidth',1.2);
        elseif contains(out,"mouth_flares")
            scatter(ax,xx,yy,145,'^','filled','MarkerFaceColor',cfg.c.fePartial, ...
                'MarkerEdgeColor','w','LineWidth',1.2);
        else
            scatter(ax,xx,yy,125,'x','MarkerEdgeColor',cfg.c.feClosed,'LineWidth',2.5);
        end
        dy=1.25;
        if fe.FE_ID(i)=="F3"; dy=-1.5; end
        if fe.FE_ID(i)=="F4"; dy=1.0; end
        text(ax,xx+0.35,yy+dy,fe.FE_ID(i),'FontSize',12,'FontWeight','bold');
    end
    xlim(ax,[-11.25 11.25]); ylim(ax,[-22.25 26.75]);
    xlabel(ax,'Physical kink coordinate x_k (mm)');
    ylabel(ax,'Physical kink/slit coordinate y_k (mm)');
    set(ax,'FontName',cfg.fontName,'FontSize',cfg.axisFontSize, ...
        'FontWeight','bold','LineWidth',cfg.axisLineWidth,'TickDir','out', ...
        'Box','on','Layer','top');
end
text(ax1,-0.14,1.10,'a','Units','normalized','FontSize',cfg.panelFontSize, ...
    'FontWeight','bold','VerticalAlignment','top');
text(ax2,-0.14,1.10,'b','Units','normalized','FontSize',cfg.panelFontSize, ...
    'FontWeight','bold','VerticalAlignment','top');

%% Legend and output
h(1)=patch(ax1,nan,nan,cfg.c.release008,'EdgeColor','none');
h(2)=patch(ax1,nan,nan,cfg.c.delayed,'EdgeColor','none');
h(3)=patch(ax1,nan,nan,cfg.c.noSwitch,'EdgeColor',[0.65 0.64 0.62]);
h(4)=patch(ax1,nan,nan,cfg.c.unclassified,'EdgeColor',[0.65 0.64 0.62]);
lg=legend(ax1,h,{'\epsilon\leq0.08','0.08<\epsilon\leq0.40', ...
    'no release found to \epsilon=0.40','x_k=0 unclassified'}, ...
    'Location','southoutside','NumColumns',2,'Box','off');
lg.FontSize=cfg.legendFontSize;

annotation(fig,'textbox',[0.19 0.005 0.62 0.035], ...
    'String','Cells and contours are reduced-model results; only F1--F6 are Abaqus simulations.', ...
    'EdgeColor','none','HorizontalAlignment','center','FontName',cfg.fontName, ...
    'FontSize',11);

exportgraphics(fig,fullfile(figureDir,'02_two_dimensional_release_maps_matlab.png'), ...
    'Resolution',400,'BackgroundColor','white');
exportgraphics(fig,fullfile(figureDir,'02_two_dimensional_release_maps_matlab.pdf'), ...
    'ContentType','vector','BackgroundColor','white');

%% Helpers
function e=cellEdges(v)
v=v(:)'; m=0.5*(v(1:end-1)+v(2:end));
e=[v(1)-(m(1)-v(1)),m,v(end)+(v(end)-m(end))];
end

function zpad=padFaces(z)
zpad=nan(size(z,1)+1,size(z,2)+1);
zpad(1:end-1,1:end-1)=z;
zpad(end,1:end-1)=z(end,:);
zpad(1:end-1,end)=z(:,end);
zpad(end,end)=z(end,end);
end

function cmap=interpolateMap(anchor,n)
x=linspace(0,1,size(anchor,1));
xi=linspace(0,1,n);
cmap=[interp1(x,anchor(:,1),xi)',interp1(x,anchor(:,2),xi)',interp1(x,anchor(:,3),xi)'];
end

