import re
INDUSTRIES=['AI 与数据智能','软件开发与运维','金融与量化','医疗与生命科学','教育与知识管理','电商与企业运营','设计与内容创作','网络安全','物联网与工业','其他','待归类']
SCENARIOS=['全部','AI 应用开发','自动化工作流','模型推理','知识库与 RAG','数据分析']
def industry_for(r,overrides=None):
    if overrides and r['name'] in overrides:return overrides[r['name']]
    s=' '.join([r['name'],r.get('description') or '',r.get('introduction') or '',r.get('useCases') or '', ' '.join(r.get('topics') or [])]).lower()
    rules=[('金融与量化',r'trading|backtest|quant[- ]|金融|量化|交易策略'),('医疗与生命科学',r'\bmedical\b|\bclinical\b|bioinformatics|genomics|医疗'),('网络安全',r'cybersecurity|penetration|pentest|vulnerability|安全评估|漏洞|红队'),('物联网与工业',r'\biot\b|robotics|embedded|firmware|物联网|工业|固件'),('教育与知识管理',r'tutorial|curriculum|interview|course|教育|学习资料|辅导'),('设计与内容创作',r'video|animation|image generat|blender|3d model|视频|三维|图像创作|像素'),('电商与企业运营',r'ecommerce|\berp\b|\bcrm\b|marketing|企业办公|团队协作|营销|电商')]
    for label,pattern in rules:
        if re.search(pattern,s):return label
    if re.search(r'\bai\b|\bllm\b|agent|machine.learning|vector|人工智能|大模型|智能体|知识库',s):return INDUSTRIES[0]
    return INDUSTRIES[1] if r.get('group') in ('dev','web','infra','data','mobile') else '待归类'
def scenario_for(r):
    s=(r['name']+' '+(r.get('description') or '')+' '+r.get('useCases','')).lower()
    for label,pattern in [('自动化工作流',r'workflow|automation|工作流|业务流程'),('知识库与 RAG',r'\brag\b|knowledge|vector|知识库'),('模型推理',r'inference|ollama|模型推理|本地模型'),('数据分析',r'analytics|analysis|数据分析')]:
        if re.search(pattern,s):return label
    return 'AI 应用开发'
def validate_config(v):
    if not isinstance(v,dict) or not isinstance(v.get('assignments',{}),dict):raise ValueError('配置格式不正确')
    a=v.get('assignments',{});names=v.get('categories',INDUSTRIES)
    if len(a)>2000 or any(not re.fullmatch(r'[\w.-]+/[\w.-]+',k) or not isinstance(x,str) or not 1<=len(x)<=35 for k,x in a.items()):raise ValueError('归类数据不正确')
    if not isinstance(names,list) or not names or len(names)>35 or any(not isinstance(x,str) or not 1<=len(x)<=35 for x in names):raise ValueError('分类列表不正确')
    return {'categories':list(dict.fromkeys(names+list(a.values()))),'assignments':a}
