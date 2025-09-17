import copy
from collections import OrderedDict

from flask import jsonify, current_app, Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

from ...models import Power
from ...schemas import PowerOutSchema

bp = Blueprint('rights', __name__, url_prefix='/rights')


# 渲染配置（无需登录）
@bp.get('/configs')
def configs():
    # 网站配置
    config = dict(logo={
        # 网站名称
        "title": current_app.config.get("SYSTEM_NAME"),
        # 网站图标
        "image": "/static/system/admin/images/logo.png"
        # 菜单配置
    }, menu={
        # 菜单数据来源
        "data": "/system/rights/menu",
        "collaspe": False,
        # 是否同时只打开一个菜单目录（关闭则可多开）
        "accordion": False,
        "method": "GET",
        # 是否开启多系统菜单模式
        "control": False,
        # 顶部菜单宽度 PX
        "controlWidth": 500,
        # 默认选中的菜单项
        "select": "0",
        # 默认展开的根目录索引（仅无 control 模式）
        "defaultOpen": 0,
        # 是否开启异步菜单，false 时 data 属性设置为菜单数据，false 时为 json 文件或后端接口
        "async": True
    }, tab={
        # 是否开启多选项卡
        "enable": True,
        # 切换选项卡时，是否刷新页面状态
        "keepState": True,
        # 是否开启 Tab 记忆
        "session": True,
        # 最大可打开的选项卡数量
        "max": 30,
        "index": {
            # 标识 ID , 建议与菜单项中的 ID 一致
            "id": "10",
            # 页面地址 - 设为病虫害预测-水稻页面
            "href": "/system/bug/",
            # 标题
            "title": "水稻预测"
        }
    }, theme={
        # 默认主题色，对应 colors 配置中的 ID 标识
        "defaultColor": "2",
        # 默认的菜单主题 dark-theme 黑 / light-theme 白
        "defaultMenu": "dark-theme",
        # 是否允许用户切换主题，false 时关闭自定义主题面板
        "allowCustom": True
    }, colors=[{
        "id": "1",
        "color": "#2d8cf0"
    },
        {
            "id": "2",
            "color": "#5FB878"
        },
        {
            "id": "3",
            "color": "#1E9FFF"
        }, {
            "id": "4",
            "color": "#FFB800"
        }, {
            "id": "5",
            "color": "darkgray"
        }
    ], links=current_app.config.get("SYSTEM_PANEL_LINKS"), other={
        # 主页动画时长
        "keepLoad": 0,
        # 布局顶部主题
        "autoHead": False
    }, header=False)
    return jsonify(config)


# 菜单（无需登录、无需权限，直接返回全部启用的菜单，类型限目录/菜单）
@bp.get('/menu')
def menu():
    """返回侧边菜单的树形数据，按父子层级一层一层展示。

    字段兼容 Pear Admin 侧边栏：id、title、href、icon、type、openType、parentId、children
    """
    # 先取全部权限节点，构建完整 parent-children 结构，避免父级被过滤后子级提升为根导致扁平化
    powers = Power.query.all()
    power_schema = PowerOutSchema(many=True)
    raw_items = power_schema.dump(powers)

    # 统一键名，补充 parentId，移除不必要字段
    items = []
    for it in raw_items:
        # 将类型与父级、排序强制转换为数字，避免前端严格等于判断失败
        type_value = it.get('type')
        try:
            type_value = int(type_value) if type_value is not None else 0
        except Exception:
            type_value = 0

        parent_id_value = it.get('parent_id') or 0
        try:
            parent_id_value = int(parent_id_value)
        except Exception:
            parent_id_value = 0

        sort_value = it.get('sort') or 0
        try:
            sort_value = int(sort_value)
        except Exception:
            sort_value = 0

        # 统一将 id 转为整型，避免与 parentId 类型不一致导致无法挂接子节点
        id_value = it.get('id')
        try:
            id_value = int(id_value) if id_value is not None else 0
        except Exception:
            id_value = 0

        items.append({
            'id': id_value,
            'title': it.get('title'),
            'href': it.get('href'),
            'icon': it.get('icon'),
            'type': type_value,        # 0 目录, 1 菜单
            'openType': it.get('openType'),
            'parentId': parent_id_value,
            'sort': sort_value,
            'enable': it.get('enable'),
            # 默认不展开，由前端控制
            'spread': False,
        })

    # 构建 id -> 节点 映射，并挂上 children
    id_to_node = {}
    for it in items:
        it['children'] = []
        id_to_node[it['id']] = it

    # 组装树
    roots = []
    for it in items:
        pid = it.get('parentId')
        if not pid:
            # 仅允许目录作为根；菜单若无父级，直接丢弃，避免平铺
            if it.get('type') == 0:
                roots.append(it)
            continue
        else:
            parent = id_to_node.get(pid)
            if parent:
                parent['children'].append(it)
            else:
                # 父节点缺失：不降级为根，丢弃悬挂节点，避免把所有子菜单打平到根
                continue

    # 排序（根与各层 children 都按 sort、id）
    def sort_nodes(nodes):
        nodes.sort(key=lambda x: (x.get('sort') or 0, x.get('id') or 0))
        for n in nodes:
            if n.get('children'):
                sort_nodes(n['children'])

    sort_nodes(roots)

    # 递归过滤：仅保留启用的目录/菜单(type 0/1)，父级若不满足则整棵子树隐藏
    def filter_enabled(nodes):
        kept = []
        for n in nodes:
            node_type = n.get('type')
            node_enable = n.get('enable')
            if node_type in (0, 1) and int(node_enable or 0) == 1:
                if n.get('children'):
                    n['children'] = filter_enabled(n['children'])
                kept.append(n)
        return kept

    roots = filter_enabled(roots)

    # 清理空 children，避免前端展示空目录
    def prune(nodes):
        for n in nodes:
            if n.get('children') == []:
                n.pop('children')
        for n in nodes:
            if n.get('children'):
                prune(n['children'])

    prune(roots)
    return jsonify(roots)

# 控制台页面
@bp.get('/welcome')
def welcome():
    # 将旧首页重定向到水稻病虫害预测页面
    try:
        return redirect(url_for('system.bug.main'))
    except Exception:
        return redirect('/system/bug/')
