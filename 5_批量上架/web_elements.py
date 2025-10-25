"""
TEMU自动上架系统元素定位常量
该模块定义了所有在自动化流程中需要定位的Web元素，使用Selenium的定位策略
"""

from selenium.webdriver.common.by import By

class WebElements:
    """所有Web元素定位的常量定义
    该类包含了系统中所有需要定位的页面元素，按照功能模块进行分组
    """
    
    # 商品编辑页面相关元素
    # 用于检测页面是否加载完成
    PRODUCT_PAGE_LOADED = (By.ID, "productProductInfo")
    
    # 分类选择相关元素
    # 用于检测是否已选择产品分类
    CATEGORY_PLACEHOLDER = (By.XPATH, "//span[contains(@class, 'ant-select-selection-placeholder') and contains(text(), '请选择分类')]")
    
    # 标题输入框
    # 用于输入产品标题和英文标题
    PRODUCT_TITLE_INPUT = (By.XPATH, "//label[contains(text(), '产品标题')]/following::input[1]")
    ENGLISH_TITLE_INPUT = (By.XPATH, "//label[contains(text(), '英文标题')]/following::input[1]")
    
    # SKU相关元素
    # 用于SKU的自动生成和设置
    SKU_GENERATE_BUTTON = (By.XPATH, '//*[@id="skuDataInfo"]//span[contains(., "一键生成")]')
    SKU_PREFIX_INPUT = (By.XPATH, '//input[@name="skuPrefix" and @placeholder="编码前缀"]')
    SKU_SET_BUTTON = (By.XPATH, '//button[@type="button" and span[text()="设置"]]')
    
    # 图片操作相关元素
    # 用于选择和上传图片
    SELECT_IMAGE_BUTTON = (By.XPATH, "//button[contains(., '选择图片')]")
    LOCAL_IMAGE_OPTION = (By.XPATH, "//li[contains(., '本地图片')]")
    WEB_IMAGE_OPTION = (By.XPATH, "//li[contains(., '网络图片')]")
    IMAGE_URL_TEXTAREA = (By.XPATH, "//textarea[@placeholder='请填写图片URL地址，多个地址用回车换行']")
    IMAGE_CONFIRM_BUTTON = (By.XPATH, "//div[@class='ant-modal-footer']//button[span[text()='添加']]")
    
    # 变种信息图片相关元素
    # 用于批量操作变种信息图片
    VARIANT_IMAGE_DROPDOWN = (By.XPATH, "//a[.//span[contains(text(), '批量')]]")
    CLEAR_IMAGES_OPTION = (By.XPATH, "//li[contains(., '清空图片')]")
    CONFIRM_BUTTON = (By.XPATH, "//button[.//span[contains(text(), '确 定') or contains(text(), '确定')]]")
    
    # 素材图相关元素
    # 用于刷新素材图
    REFRESH_MATERIAL_IMAGES_BUTTON = (By.XPATH, "//a[@title='刷新' and @class='attach-icons f18 v-middle m-l-auto']")
    
    # 发布相关元素
    # 用于执行商品发布流程
    PUBLISH_BUTTON = (By.XPATH, "//button[contains(@class, 'ant-btn') and .//span[text()='发布']]")
    PUBLISH_IMMEDIATELY_OPTION = (By.XPATH, "//li[contains(@class, 'ant-dropdown-menu-item') and .//span[text()='立即发布']]")
    CONTINUE_PUBLISH_BUTTON = (By.XPATH, "//button[.//span[text()='继续刊登']]")
    CREATE_NEW_PRODUCT_OPTION = (By.XPATH, "//li[.//span[text()='创建新产品(保留已填内容)']]")
    
    # 图片空间相关元素
    # 用于管理和清理图片空间
    ALBUM_PAGE_LOADED = (By.ID, "albumListBody")
    ALBUM_CATEGORY_OPTION = (By.XPATH, "//div[@title='{}' and contains(@class, 'myj_tree_node')]")
    ALBUM_SELECT_ALL = (By.XPATH, "//*[@id='albumListBody']/div[2]/label")
    ALBUM_SELECTED_COUNT = (By.XPATH, "//span[contains(text(), '已选择')]")
    ALBUM_DELETE_BUTTON = (By.XPATH, "//button[contains(., '删除')]")
    ALBUM_DELETE_CONFIRM = (By.XPATH, "//div[@class='modal-alert']//button[@class='button btn-determine' and text()='确定']")
    ALBUM_NEXT_PAGE = (By.XPATH, "//a[@title='下一页']")