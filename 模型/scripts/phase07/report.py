"""Publish tallies from checked files; keep historical logs and references intact."""
from release import *
from collections import Counter
def report():
    digest=approval()
    pub=read(D/'published.json')
    a=read(D/'readback_delivery.json');g=read(D/'grade_report.json');c=read(D/'contacts.json');r=read(D/'collisions_delivery.json')
    assert digest==sha(master)==pub['sha256']
    bk=read(D/'backups_verified.json')
    assert bk['all_verified']
    rim=read(D/'perimeter_patch.json')
    assert rim==a['verified_perimeter'] and rim['final_gap_max_m']==0
    adj=read(D/'site_adjustment.json');fp=read(docs/'footprints_phase07.json')
    old=g['roads_old'];new=g['roads_new']
    delta=fp['phase07']['base_delta_m']
    ids={'C01':'食堂','C05':'俊逸園','C07':'逸群園','C15':'博雅樓','D01':'體育館','D02':'西看台與主席台','D03':'北側弧形看台'}
    note={'C01':'與南側原有台階及操場西北側低地相接','C05':'減少與西環路之間的局部陡坡','C07':'銜接兩棟宿舍之間的坡地','C15':'銜接球場北側道路與入口','D01':'讓南入口與既有台階接上場外平台','D02':'貼齊跑道西側場坪','D03':'前排貼齊跑道，後側依座席弧度墊坡'}
    rows=[]
    for k,n in ids.items():
        z=next(b['base_z'] for b in fp['buildings'] if b['id'].split('_')[0]==k)
        rows.append(f'| {k} {n} | {z-delta[k]:.2f} | {z:.2f} | {delta[k]:+.2f} | {note[k]} |')
    rows='\n'.join(rows)
    table='\n'.join('| '+q['name']+' | '+q['date'].replace('T',' ')+' | '+str(q['count'])+' |' for q in bk['backups'])
    stamp=pub['time']
    refs='　·　'.join(f'[{k}](../模型/renders/phase07/pano/{k}/pano_diff.png)' for k in ['C01','C05_C07','C15','D01','D02','D03','D04','C09','A01','B02a'] if (D/'pano'/k/'pano_diff.png').exists())
    preview=''
    for title,path in [('校區八鏡總覽','showcase.jpg'),('同機位前後對照','before_after.jpg'),('重點近景','detail_review.jpg'),('地形高差圖','grade_delta.png'),('滑動比較','compare.html'),('衛星疊合','sat/delivery/sat_diff.png'),('720yun 覆核','panorama_review.jpg')]:
        if (D/path).exists():preview+=f'[{title}](../模型/renders/phase07/{path})　'
    text=f"""# 階段 7　全校地形與動線優化

{stamp}　[主檔](../模型/campus_final_master.blend)　[獨立版本](../模型/campus_phase07_optimized.blend)　[基底高程表](footprints_phase07.json)

{preview}

## 版本與適用範圍

從 6.6.1 小水塘修正版起步，保留階段 6 的貼圖、玻璃、真葉片、遠山林帶、日暮燈光和階段 6.5、6.6 的建築細節。31 棟建築的平面位置及朝向均未改。7 棟採用下表的局部相對高程，其他 24 棟維持原標高。各子物件跟隨其建築根節點一次。

南門維持本地零點。原始 Copernicus 高程網格為 {g['source_step_m']:g} 公尺，區內僅有 {g['raw_height_samples']:,} 個來源格點。新地形結合相鄰道路、門檻、看台、場地和水岸的相對關係，供場景視覺與接地使用。標高、台階淨寬、級數、步道、停車格及新增綠化均含推估，無工程測量精度。衛星影像用於平面核對，單張全景無法證實精確高程。

| 建築 | 原標高 m | 採用標高 m | 變動 m | 調整依據 |
|---|---:|---:|---:|---|
{rows}

## 施工內容與檢查

- 圖書館 B02a 的東、西連廊灰色面層與檐口原本等高，在 Cycles 產生黑斑。依 [s_3623730](../模型/renders/phase07/pano/B02a/pano_diff.png) 核對顏色與投影，將面層頂部從局部 11.480 m 抬至 11.535 m。板底、寬度、跨度、材質及女兒牆沿用原狀。5.5 cm 是消除共面的建模值。可查閱[修正前](../模型/renders/phase07/bridge_before.png)和[頂點紀錄](../模型/renders/phase07/bridge_delta.json)。

- 以 45 條道路中心線的縱坡、交叉口和入口約束求解。鋪面與地形共用邊線和三角面，依原有 RoadV 屬性保留車轍及路緣積塵。西側宿舍、東側實訓樓門洞和圖書館前路段作了局部調線。道路導引線已重投影，另整理 16 處行穿線及 22 處減速帶，並在 D04 通道補一處行穿線。
- 原路帶中心取樣總長 {old['length_m']:,.1f} m，其中約 {old['over_15_m']:.1f} m 的縱坡超過 15%，最大 {old['max_grade']:.1%}。新路網約 {new['metres']:,.1f} m，每隔至多 0.6 m 測得最大縱坡 {new['max_grade']:.2%}，超過 15% 的長度為 {new['over_15']:.1f} m。五類車道的三角面最大合成坡度為 {g['road_surface_max_grade']:.2%}。前後路線及取樣方式略有不同。統計不含人行道、擋土坡、台階與山坡，不作無障礙或道路規範認證。
- 完整整平操場場坪和兩端彎道。西、東及上層球區分級，恢復背靠背的球架、紅色踏階和藍色看台。北側設四面網球場，最北側目視用途未定，採用素面舖地。運動場配置參照衛星影像及 [s_3623727](../模型/renders/phase07/courtsref.jpg)。
- 啟智樓與圖書館間採用 [s_4052727](../模型/renders/phase07/4052727rdetail.jpg) 可見的四段階梯。食堂、看台側的地形參照 [s_3623710](../模型/renders/phase07/3623710bdetail.jpg)。共補整 19 組主要階梯、3 段補接和 D04 中央門洞北口 9 級踏階，並保留原建築附屬台階。
- 用 5 個球區、操場與各段踏步組成 {c['controls']} 個檢查輪廓。把每一片地形三角面裁到輪廓內，在 {c['overlay_vertices']:,} 個交界頂點計算相對高差。局部修低 {c['edited']} 個地形頂點，鎖住 {c['locked']:,} 個車道頂點，最後地面至少低於受檢完成面 {-100*c['peak_after']:.2f} cm。另在主要階梯抽查 {g['total_tread_tests']:,} 點，突出 {g['protrusions']} 點。此項只檢查所列輪廓的地形接觸。
- 東南鳥瞰的日間與暮色畫面曾在山脊交界漏出天空。DEM 邊界 {rim['paired_edges']} 條邊中，原有 {rim['changed_over_mm']} 個頂點的高差超過 1 mm，最大 {rim['initial_gap_max_m']:.2f} m。保持地形與遠山網格拓撲，將遠山內圈貼齊地形，改動由內往外漸減，到第 6 圈歸零。外側 69 圈不變。沿用林帶的樹種、平面位置與縮放，重算 {sum(rim['roots_adjusted'].values())} 個植栽原點的高度。所有邊的端點座標均相同，原漏光的 5 處共 125 條檢查射線不再穿過縫隙。[修補紀錄](../模型/renders/phase07/perimeter_patch.json)　[修補前夜景](../模型/renders/phase07/pre_rim/07.png)　[修補後夜景](../模型/renders/phase07/final/07.png)
- 兩座池的水體頂點、貼圖和封閉側底面保留，重新調整岸石、池床和步道。北塘保留 64 個水體頂點，飛夢湖保留 136 個，開放邊均為 0。27 輛原車按四輪下方地面調整位置與角度，245 盞路燈保留原配對光源。
- 保留原散佈群組並以既有資產補植。重跑 env_props 的 SpatialMask，納入修正後的道路及建築範圍。檢查 {r['plants']:,} 個實際植被和岸石實例、{r['buildings']} 個建築網格，{r['broadphase']:,} 組包圍盒候選逐一用原始葉片網格檢查，非預期相交 {len(r['overlaps'])}，建物、道路和水面種植原點違規 {len(r['origin_violations'])}。南門花台的 {r['counts']['gate']:,} 個原有植栽點、湖心島及水生植被分組核對，允許設計內的接觸。
- Blender 5.2.6 LTS 回讀 {a['objects']:,} 個物件。比對 {a['protected_meshes']:,} 個既有網格的頂點、面連接與材質槽。B02a 的 8 個屋面頂點與遠山內側的 {rim['inner_vertices_changed']:,} 個頂點已另存高程差。校驗先核對各點實際標高，再在座標副本還原調整前的值，整組雜湊與 6.6.1 相符。77 個材質的節點配置、75 張封裝影像的雜湊、相機、燈光資料和雙 HDRI 均一致。沒有缺失外部檔案或數字尾碼重複材質。

### 原圖覆核

{refs}

對照沿用先前階段的裁片和鏡位。C15 裁片仍見施工中的樓體，無法據此確認完工立面。C01 屋面髒污程度、D02 與 D03 的藍色座席色澤、校外林帶密度與現地仍有差異。實景拍攝時間、樹冠遮擋、透視及場地改建都會影響吻合度。校外道路在資料範圍邊界截斷，周邊植被僅作銜接。

## 回復及重建資料

主檔與獨立檔的 SHA-256 均為 `{digest}`。原始主檔位於 [00_before_survey](../模型/backups/phase07/00_before_survey/campus_final_master.blend)。需要回復時先另開備份檢查，避免覆蓋新編輯。各目錄有 checksums.json，含對應檔案的雜湊、大小和來源。

| 備份 | 本機時間 | 檔案數 |
|---|---|---:|
{table}

[最終檢核](../模型/renders/phase07/delivery_check.json)　[展示圖檔案清單](../模型/renders/phase07/render_manifest.json)　[備份驗證](../模型/renders/phase07/backups_verified.json)　[回讀](../模型/renders/phase07/readback_delivery.json)　[碰撞](../模型/renders/phase07/collisions_delivery.json)　[高程](../模型/renders/phase07/grade_report.json)　[輪廓交集](../模型/renders/phase07/contacts.json)

- [terrain_delivery.npz](../模型/renders/phase07/terrain_delivery.npz) 存有最終三角網。Campus_Terrain_Graded 為世界座標，後綴 __tri 的陣列為零起始索引。[5 m 取樣](../模型/renders/phase07/grade_phase07_5m.npz) 含 x_m、y_m、z_original_m、z_ground_m 和 delta_m，陣列按北向列、東向欄排列。5 m 是衍生取樣間隔。
- [原始足跡](footprints.json) 和 [原始 DEM](../素材/references/terrain_dem.json) 的雜湊未變。階段 7 的標高請讀 [獨立足跡表](footprints_phase07.json)。歷史重建器仍讀舊版資料，直接重跑將不含本次補丁。
- [階段 7 程式](../模型/scripts/phase07/) 分成外部 Python 的幾何計算和 Blender 的場景套用。以獨立版為後續編輯起點。校驗腳本及檢查順序詳見 [重現說明](../模型/scripts/phase07/README.md)。
"""
    replace_text(docs/'07_全校地形與動線優化.md',text)
    path=docs/'errata_720yun.md'
    md=path.read_text(encoding='utf-8-sig')
    if '## 階段 7　地形與動線覆核' not in md:
        md=md.replace('最新交付為 [6.6.1 小水塘修正版]', '最新交付為 [階段 7 全校優化版](../模型/campus_phase07_optimized.blend)，見[地形與動線覆核](07_全校地形與動線優化.md)。前版為 [6.6.1 小水塘修正版]',1)
        md=md.rstrip()+f"""

## 階段 7　地形與動線覆核

{stamp} 以 6.6.1 為底稿。保留建築平面及雙層玻璃，分別調整 C01、C05、C07、C15、D01、D02、D03 標高。s_4052727、s_3623710 及 s_3623727 用於核對分段階梯、看台與球場。場地高程和台階尺寸屬相對估值。D04 保留 6.6 的中央開口並補設場外踏階。兩座水體仍為封閉網格。詳見[高程表和驗證範圍](07_全校地形與動線優化.md)、[衛星疊合](../模型/renders/phase07/sat/delivery/sat_diff.png)。
"""
        replace_text(path,md)
    if '## 階段 7　圖書館連廊屋面' not in md:
        md=md.rstrip()+f"""

## 階段 7　圖書館連廊屋面

{stamp}　B02a。s_3623730 的淺灰色平屋面在初版渲染中整塊發黑。兩側連廊灰色面層與檐口上表面均位於局部 11.48 m。修正建模程式 b02a_library.py，並將現有模型兩片面層共 8 個頂點抬高 0.055 m，保留板底 11.32 m 及 MAT_Roof_FlatGray。此為消除共面的調整，厚度未經測量。相同視角複核確認已恢復淺灰色。[原黑斑](../模型/renders/phase07/bridge_before.png)　[修正與實景對照](../模型/renders/phase07/pano/B02a/pano_diff.png)
"""
        replace_text(path,md)
    if '## 階段 7　地形外緣' not in md:
        md=md.rstrip()+f"""

## 階段 7　地形外緣

{stamp}　鳥瞰日景及暮色可見林地的細長亮線。射線追蹤確認源於 DEM 與遠山交界高差。保留原遠山，調整靠 DEM 的 5 圈頂點及附近 {sum(rim['roots_adjusted'].values())} 個植栽基點，全周 876 條邊逐一對齊。此為視覺接縫修補，校外地形仍採推估。[校驗與資料](07_全校地形與動線優化.md)　[修正後](../模型/renders/phase07/final/07.png)
"""
        replace_text(path,md)
    logfile=docs/'refine_log.md'
    if digest not in logfile.read_text(encoding='utf-8-sig'):
        with logfile.open('a',encoding='utf-8') as f:
            f.write(f"\n- {stamp} P07 完成第 10 組備份後修正遠山與 DEM 的交界。前 {rim['rings']} 圈逐漸銜接，{rim['paired_edges']} 條邊逐一吻合，調整 {sum(rim['roots_adjusted'].values())} 個原有植栽原點的標高。已復驗 {sum(i['count'] for i in bk['backups'])} 個備份檔、兩座水體、路面、台階、植栽及建築原有網格。車道中心線最高縱坡 {new['max_grade']:.2%}，檢查後建築與植栽非預期交集為 0。主檔與獨立版 SHA-256 同為 {digest}。保留 77 個材質、75 張封裝影像與兩套 HDRI。[階段 7 報告](07_全校地形與動線優化.md)　[8 個展示鏡頭](../模型/renders/phase07/showcase.jpg)　[10 組 720yun 對照](../模型/renders/phase07/panorama_review.jpg)\n")
    print('report',digest)
if __name__=='__main__':report()
