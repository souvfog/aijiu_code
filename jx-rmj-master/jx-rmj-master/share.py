class ShareInfo:
    camx_w_location = 0  # 灸条位置：x值，对应宽，水平摄像头
    camx_h_location = 0  # 灸条位置：y值，对应长
    camx_w1 = 0  # 电子围栏左上角
    camx_w2 = 0  # 电子围栏右上角
    camx_h1 = 0  # 左下角
    camx_h2 = 0  # 右下角

    camy_w_location = 0  # 灸条位置：x值，对应宽，垂直摄像头
    camy_h_location = 0  # 灸条位置：y值，对应长
    camy_w1 = 0  # 电子围栏左上角
    camy_w2 = 0  # 电子围栏右上角
    camy_h1 = 0  # 左下角
    camy_h2 = 0  # 右下角
    verifyPage = None  # 激活码
    login = None  # 登录页面
    main = None  # 主页面
    register = None  # 注册页面
    logger = None  # 日志记录
    out_deadline = 0  # 软件是否过期