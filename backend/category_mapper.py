# 垃圾分类映射模块
# 处理垃圾类别的分类和信息管理

import re

# 垃圾分类映射
def parse_class_name(class_name):
    """解析类名，提取分类和物品名称
    
    Args:
        class_name: 类名，格式为"分类-物品名"
        
    Returns:
        (category_key, item_name): 分类键和物品名称
    """
    m = _PREFIX_PATTERN.match(class_name)
    if m:
        return CATEGORY_PREFIX_MAP[m.group(1)], m.group(2)
    return "other", class_name


def get_category(class_name):
    """获取物品的分类
    
    Args:
        class_name: 类名
        
    Returns:
        category_key: 分类键
    """
    cat_key, _ = parse_class_name(class_name)
    return cat_key


def get_category_info(category_key):
    """获取分类信息
    
    Args:
        category_key: 分类键
        
    Returns:
        category_info: 分类信息字典
    """
    return CATEGORY_MAPPING.get(category_key, CATEGORY_MAPPING["other"])


def get_item_chinese_name(class_name):
    """获取物品的中文名称
    
    Args:
        class_name: 类名
        
    Returns:
        item_name: 物品中文名称
    """
    _, item_name = parse_class_name(class_name)
    return item_name


# 垃圾分类映射字典
CATEGORY_MAPPING = {
    "kitchen": {
        "name": "厨余垃圾",
        "color": "#27ae60",
        "icon": "🍃",
        "description": "食材废料、剩饭剩菜、过期食品、瓜皮果核等易腐的生物质废弃物"
    },
    "recyclable": {
        "name": "可回收物",
        "color": "#1a9f3f",
        "icon": "♻️",
        "description": "适宜回收利用和资源化利用的生活废弃物"
    },
    "other": {
        "name": "其他垃圾",
        "color": "#7f8c8d",
        "icon": "🗑️",
        "description": "除可回收物、有害垃圾、厨余垃圾以外的其他生活废弃物"
    },
    "hazardous": {
        "name": "有害垃圾",
        "color": "#e74c3c",
        "icon": "☠️",
        "description": "对人体健康或自然环境造成直接或潜在危害的废弃物"
    }
}

# 分类前缀映射
CATEGORY_PREFIX_MAP = {
    "厨余垃圾": "kitchen",
    "可回收物": "recyclable",
    "其他垃圾": "other",
    "其它垃圾": "other",
    "有害垃圾": "hazardous"
}

# 类名匹配正则表达式
_PREFIX_PATTERN = re.compile(r'^(' + '|'.join(re.escape(p) for p in CATEGORY_PREFIX_MAP) + r')-(.+)$')
