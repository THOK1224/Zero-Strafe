"""UE 材质图。世界投影使用厘米，Poly Haven 的 GL 法线在导入时翻转绿色通道。"""
import unreal as ue

from import_v02_assets import _run_import_task, get_or_create_material, get_or_create_mi, MEL, EAL

TEXTURES = "/Game/ZeroStrafe/Props/Textures_CC0"
SURFACES = {"Concrete":"asphalt_03", "DarkMetal":"blue_metal_plate", "TrimPanel":"concrete_panels"}
PROP = ue.MaterialProperty


def _custom(mat, name, kind, code, x, y, **inputs):
    node = MEL.create_material_expression(mat, ue.MaterialExpressionCustom, x, y)
    node.set_editor_property("description", name)
    node.set_editor_property("output_type", getattr(ue.CustomMaterialOutputType, "CMOT_FLOAT"+str(kind)))
    node.set_editor_property("code", code)
    pins = []
    for key in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", key)
        pins.append(pin)
    node.set_editor_property("inputs", pins)
    for key, source in inputs.items():
        assert MEL.connect_material_expressions(source, "", node, key), (name,key)
    return node


def _texture(mat, folder, group, layer, uv, y, prefix=""):
    name = f"{group}_{layer}_2k"
    path = TEXTURES+"/"+name
    if not EAL.does_asset_exist(path):
        assert _run_import_task(str(folder/group/(name+".jpg")), TEXTURES, name, replace=False)
    tex = ue.load_asset(path)
    assert tex, path
    sampler = "COLOR"
    if layer != "diff":
        normal = layer == "nor_gl"
        sampler = "NORMAL" if normal else "MASKS"
        tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP
                                if normal else ue.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
        if normal:
            tex.set_editor_property("flip_green_channel", True)
        assert EAL.save_loaded_asset(tex, False)
    node = MEL.create_material_expression(mat, ue.MaterialExpressionTextureSampleParameter2D, -970, y)
    node.set_editor_property("parameter_name", prefix+layer)
    node.set_editor_property("texture", tex)
    node.set_editor_property("sampler_type", getattr(ue.MaterialSamplerType,"SAMPLERTYPE_"+sampler))
    assert MEL.connect_material_expressions(uv, "", node, "UVs")
    return node


def finish_surface(mat, suffix, folder, tint, metal, rough):
    """按表面主轴投影，避免相邻模块重复使用相同 UV。"""
    group = SURFACES[suffix]
    p = MEL.create_material_expression(mat, ue.MaterialExpressionWorldPosition,-1910,-300)
    n = MEL.create_material_expression(mat, ue.MaterialExpressionVertexNormalWS,-1910,0)
    uv = _custom(mat, "World projection", 2, """
        float3 a=abs(N);
        return (a.z>=max(a.x,a.y) ? P.xy : (a.x>a.y ? P.yz : P.xz)) / 537.0;
    """,-1490,0,P=p,N=n)
    albedo,arm,normal = [_texture(mat,folder,group,k,uv,i*370-560)
                          for i,k in enumerate(("diff","arm","nor_gl"))]
    wet = _custom(mat,"Rain and grime",1,"""
        float2 f=P.xy*.0037+P.z*.001;
        float pools=0;
        float weight=1;
        [unroll] for(int i=0;i<4;i++){
            float2 cell=floor(f), t=frac(f);
            t=t*t*(3-2*t);
            float4 hash=frac((cell.x+float4(0,1,0,1))*.1031+(cell.y+float4(0,0,1,1))*.1793);
            hash*=hash+31.32;
            hash=frac(hash*hash);
            float2 row=lerp(hash.xz,hash.yw,t.x);
            pools+=weight*(lerp(row.x,row.y,t.y)-.5);
            weight*=.52;
            f=float2(f.x*1.75-f.y*1.32,f.x*1.32+f.y*1.75);
        }
        return smoothstep(-.04,.18,pools+.65*(.76-Arm.g))*saturate((N.z-.75)*5.0);
    """,-600,-700,P=p,N=n,Arm=arm)
    color = _custom(mat,"Worn edges",3,"""
        float3 a=abs(N);
        float wear=saturate((1-max(a.x,max(a.y,a.z)))*4);
        float grime=.8+.2*sin(dot(P,float3(.002,.003,.006))+9*Arm.g);
        float3 paint=Tint*(.32+3.3*D)*grime*(.5+.5*Arm.r);
        return lerp(paint*(1-.53*Wet),float3(.38,.41,.44),wear*(.22+.5*D.r));
    """,-280,-520,D=albedo,Arm=arm,Tint=tint,Wet=wet,N=n,P=p)
    gloss = _custom(mat,"Puddles",1,f"""
        return lerp(clamp({rough}+(.78*Arm.g-.42),.24,.88),.075+.05*Arm.g,Wet);
    """,-280,-140,Arm=arm,Wet=wet)
    # 法线与贴图使用相同的世界投影轴，避免旋转墙体或坡面错用模型 UV 的切线。
    bump = _custom(mat,"Projected normal",3,"""
        float3 a=abs(N);
        float2 d=MapN.xy*(1.23-1.11*Wet);
        float3 b=a.z>=max(a.x,a.y) ? float3(d,0) :
                 (a.x>a.y ? float3(0,d) : float3(d.x,0,d.y));
        return normalize(N+b-dot(b,N)*N);
    """,-280,140,N=n,MapN=normal,Wet=wet)
    mat.set_editor_property("tangent_space_normal",False)
    metallic = MEL.create_material_expression(mat,ue.MaterialExpressionConstant,-280,440)
    metallic.set_editor_property("r",metal)
    for node,slot in ((color,PROP.MP_BASE_COLOR),(gloss,PROP.MP_ROUGHNESS),
                      (bump,PROP.MP_NORMAL),(metallic,PROP.MP_METALLIC)):
        assert MEL.connect_material_property(node,"",slot)


def badlands_surface(folder):
    """公路、沙地与岩壁共用 Landscape，路面与碰撞使用同一高度场。"""
    mat = get_or_create_material("/Game/ZeroStrafe/Badlands/Materials", "M_Badlands")
    MEL.delete_all_material_expressions(mat)
    p = MEL.create_material_expression(mat, ue.MaterialExpressionWorldPosition,-2200,-400)
    n = MEL.create_material_expression(mat, ue.MaterialExpressionVertexNormalWS,-2200,-100)
    uv = _custom(mat,"Ground UV",2,"""
        return (N.z>.65 ? P.xy : (abs(N.x)>abs(N.y) ? P.yz : P.xz))/680.;
    """,-1750,0,P=p,N=n)
    mask = _custom(mat,"Road, stone, paint",3,"""
        float2 q=abs(P.xy);
        float r=max(q.x,q.y), s=min(q.x,q.y);
        float d=r>39000. ? r-39000. : min(s,39000.-r);
        float road=1-smoothstep(680.,755.,d);
        float rock=max(smoothstep(300.,1000.,P.z),1-smoothstep(.64,.93,N.z));
        float dash=step(frac((s+abs(r-39000.))/620.),.56);
        float paint=max(1-smoothstep(7.,12.,abs(d-605.)),dash*(1-smoothstep(8.,13.,d)));
        return float3(road,rock,paint*step(750.,max(s,abs(r-39000.))));
    """,-1440,-520,P=p,N=n)
    for index, (layer, slot, code) in enumerate((
        ("diff",PROP.MP_BASE_COLOR,"return lerp(v*float3(1.2,.94,.83),float3(.92,.61,.19),M.z);"),
        ("arm",PROP.MP_ROUGHNESS,"return clamp(v.g,.48,.94);"),
        ("nor_gl",PROP.MP_NORMAL,"return normalize(float3(v.xy*.65, v.z));"))):
        textures = {key:_texture(mat,folder,group,layer,uv,index*1080+i*350,group+"_")
                    for i,(key,group) in enumerate((("Sand","red_sand"),("Rock","rock_face"),("Tar","road_damaged")))}
        node = _custom(mat,layer,1 if index==1 else 3,
                       "float3 v=lerp(lerp(Sand,Rock,M.y),Tar,M.x);"+code,
                       -400,index*500,M=mask,**textures)
        assert MEL.connect_material_property(node,"",slot)
    MEL.recompile_material(mat)
    assert EAL.save_loaded_asset(mat,False)
    return mat


def rotate_core(mat):
    """只旋转中心晶体与磁环，外柱和塔基仍与静态碰撞重合。"""
    offset = _custom(mat,"Core rotation",3,"""
        float2 v=P.xy-C.xy;
        if (P.z<450. || P.z>2500. || length(v)>572.) return 0;
        float a=T*(length(v)>445. ? -.13 : .21);
        float s,c;
        sincos(a,s,c);
        return float3(float2(v.x*c-v.y*s,v.x*s+v.y*c)-v,0.);
    """,-300,900,P=MEL.create_material_expression(mat,ue.MaterialExpressionWorldPosition,-810,850),
        C=MEL.create_material_expression(mat,ue.MaterialExpressionObjectPositionWS,-810,1040),
        T=MEL.create_material_expression(mat,ue.MaterialExpressionTime,-810,1260))
    assert MEL.connect_material_property(offset,"",PROP.MP_WORLD_POSITION_OFFSET)


def hologram(mat):
    """单面投影膜，四种图案共享扫描线、菲涅尔和时钟。"""
    mat.set_editor_property("blend_mode",ue.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model",ue.MaterialShadingModel.MSM_UNLIT)
    channel = MEL.create_material_expression(mat,ue.MaterialExpressionScalarParameter,-900,-500)
    channel.set_editor_property("parameter_name","Channel")
    channel.set_editor_property("default_value",1.)
    pattern = _custom(mat,"Sector display",3,"""
        float2 q=float2((C.x-P.x)*sign(C.y),P.z-C.z)/170.;
        float2 a=abs(q);
        float rim=1-smoothstep(.008,.04,min(abs(a.x-2.14),abs(a.y-.92)));
        float2 v=q+float2(.98,0);
        float r=length(v);
        float mark;
        if (Id<1.5) mark=abs(min(abs(v.x+.8*abs(v.y)-.65),abs(v.x+.8*abs(v.y)-.02)))-.13;
        else if (Id<2.5) mark=min(abs(r-.63)-.074,min(r-.23,abs(v.y+.37*v.x)-.04));
        else if (Id<3.5) mark=min(abs(abs(v.x)+abs(v.y)-.72)-.115,abs(length(v)-.16)-.084);
        else mark=max(abs(frac(v.x*3.+.5)-.5)-.27,abs(v.y)-.36-.33*cos(7*v.x));
        float icon=(1-smoothstep(-.01,.02,mark))*step(max(abs(v.x),abs(v.y)),.77);
        float2 d=q-float2(1.35,0);
        float2 u=abs(d);
        float h=abs(u.y-.60), b=abs(u.x-.34);
        float mid=Id>1.5 ? max(u.x-.36,u.y-.066) : 1;
        float caps=Id>1.5 && Id<3.5 ? max(u.x-.36,h-.066) : 1;
        float right=Id<1.5 || Id>3.5 || d.y>0 ? 1 : step(2.5,Id);
        float left=(Id>3.5 && d.y>0) || (Id>1.5 && Id<2.5 && d.y<0) ? 1 : 0;
        float side=max(b-.066,u.y-.61)+(1-(d.x>0 ? right : left));
        float num=1-smoothstep(0,.018,min(side,min(mid,caps)));
        float dash=step(abs(q.x-.27),.035)*step(a.y,.71)*step(.35,frac(q.y*8.0));
        float scan=.76+.24*sin(q.y*139.-Clock*4.);
        float3 hue=Id==2 || Id==4 ? float3(1.8,.48,.04) : float3(.035,1.34,1.84);
        return hue*(.048+icon*scan+dash*.58+rim*(.31+Edge)) + num*scan*float3(1.,1.48,1.55);
    """,-370,-130,Id=channel,P=MEL.create_material_expression(mat,ue.MaterialExpressionWorldPosition,-900,-200),
        C=MEL.create_material_expression(mat,ue.MaterialExpressionObjectPositionWS,-900,0),
        Clock=MEL.create_material_expression(mat,ue.MaterialExpressionTime,-900,200),
        Edge=MEL.create_material_expression(mat,ue.MaterialExpressionFresnel,-900,410))
    assert MEL.connect_material_property(pattern,"",PROP.MP_EMISSIVE_COLOR)


def sign_variants(folder, parent):
    """保留四个可分别指定的广告屏实例。"""
    for i in range(1,5):
        mi = get_or_create_mi(folder, f"MI_Cyber_Holo_{i}", parent)
        assert MEL.set_material_instance_scalar_parameter_value(mi,"Channel",float(i))
        MEL.update_material_instance(mi)
        assert EAL.save_loaded_asset(mi,False)
