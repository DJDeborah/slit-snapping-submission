exec((__import__('pathlib').Path(__file__).resolve().parent/'analyze_n4_sequences.py').read_text().split('cases=[]')[0])
cases=json.loads((OUT/'screen_manifest.json').read_text())
for c in cases:
    key=c['case_id'];folder=OUT/key;d=pd.read_csv(ROOT/'batch_results/cases'/key/'tracking_x_vs_u2.csv');cap=cv2.VideoCapture(c['source_video'])
    for phase,Us in [('early',[0,.25,.5,.75,1,1.5,2]),('middle',[2.5,3,3.5,4,5,6,7]),('late',[8,9,10,11,12,13,15])]:
        panel=Image.new('RGB',(7*195,4*145),'white');draw=ImageDraw.Draw(panel)
        for col,U in enumerate(Us):
            row=d.iloc[np.argmin(abs(d.u2_compression_mm-U))];fr=int(row.frame) if U>0 else 0
            cap.set(cv2.CAP_PROP_POS_FRAMES,fr);ok,bgr=cap.read()
            if not ok:continue
            im=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            for p in range(1,5):
                x=float(row[f'P{p}_x_px_raw']);y=float(row[f'P{p}_y_px_raw']);roi=im.crop((int(x)-60,int(y)-40,int(x)+60,int(y)+40)).resize((195,130))
                panel.paste(roi,(col*195,(p-1)*145+15));draw.text((col*195+2,(p-1)*145),f'S{5-p} f{fr} U={row.u2_compression_mm:.2f}',font=FONT,fill='black')
        panel.save(folder/f'slit_{phase}_atlas.jpg',quality=97)
    cap.release()
print('slit crops complete')
