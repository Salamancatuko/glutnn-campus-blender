"""切換行道樹的視窗預覽。兩種模式在正式算圖時都使用原有完整樹木。"""
import bpy

def switch_street_trees():
    data=bpy.data
    pairs=[]
    for kind in ('Canopy','Copse'):
        graph=data.node_groups['Preview only '+kind]
        slot=next(n for n in graph.nodes if n.type=='OBJECT_INFO').inputs['Object']
        old=data.objects['Viewport_'+kind]
        new=data.objects['P09_Viewer_'+kind]
        if slot.default_value not in (old,new):
            raise ValueError('預覽物件已由使用者另行設定')
        pairs.append((slot,old,new))
    use_new=not all(slot.default_value==new for slot,old,new in pairs)
    for slot,old,new in pairs:
        slot.default_value=new if use_new else old
    bpy.context.view_layer.update()
    print('已啟用道路巡查樹形' if use_new else '已還原階段六樹木預覽')

if __name__=='__main__':
    switch_street_trees()
