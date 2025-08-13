import cv2
import numpy as np
from imutils import contours

from share import ShareInfo

# 代码能够实现颜色的匹配检测，画出符合要求的区域
rectKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3))
sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))

tracking_path = []

# 贺·为了解决偏移现象引入的变量
# 扩散的最低距离
min_max_l = 90

# 两个摄像头
#match1：通过扩散算法，获得可能的轮廓信息，并且在帧上绘制轮廓，如果没有匹配，则返回False，并且在日志中警告
#如果上一帧有效，需要进行扩散算法，如果上一帧无效，直接筛选轮廓，不需要扩散。
#pre_isTrue：上一帧是否有效。isTrue:本帧是否有效
def match1(frame, centerP, maxArea, pre_centerP, pre_maxArea, pre_isTrue, max_l):
    """
    frame: 当前处理的视频帧，是一个图像矩阵。
    centerP: 用于存储检测到的颜色区域中心点坐标的列表或数组。
    maxArea: 用于存储检测到的最大外接矩形区域的参数。
    pre_centerP: 上一帧检测到的颜色区域中心点坐标。
    pre_maxArea: 上一帧检测到的最大外接矩形区域。
    pre_isTrue: 上一帧是否检测到颜色区域,上一帧是否有效
    max_l: 扩散的距离，超过这个范围的点则不加入预选中用于解决偏移现象
    """
    '''
    1280*720:720-360=360,360/2=180 (180,180+360)
            1280-640=640,640/2=320(320,320+640)
    '''
    # 限定一个最小值
    if max_l < min_max_l:
        max_l = min_max_l
    # roi=frame[180:540,320:960]
    # 颜色空间转换：RGB转HSV
    into_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # 阈值选择
    from window import color_limit1
    """
    color_limit1 和 color_limit2 变量存储了HSV颜色空间中的下限和上限，
    这些限制用于创建一个颜色的窗口，只有落在这个窗口内的颜色才会被认为是匹配的颜色。
    这些变量用于 cv2.inRange 函数，该函数根据这些阈值将图像分割成目标颜色和非目标颜色区域
    """
    # 限制在0-180之间
    if color_limit1[0] < 0:
        color_limit1[0] = 0
    if color_limit1[1] > 180:
        color_limit1[1] = 180
    lower_limit = [color_limit1[0], 43, 46]  # 定义了HSV颜色空间中的下限
    high_limit = [color_limit1[1], 255, 255]  # 定义了HSV颜色空间中的上限

    # 转换成Numpy数组
    L_limit = np.array(lower_limit)  # setting the blue lower limit
    U_limit = np.array(high_limit)  # setting the blue upper limit
    # 双阈值化操作图像

    """
    cv2.inRange: 这个函数根据指定的HSV颜色范围创建一个掩码图像。
        掩码图像是一个二值图像，其中属于指定颜色范围内的像素被设置为白色（255），而其他像素则为黑色（0）。
    into_hsv: 这是原始图像转换到HSV颜色空间的结果。
        HSV颜色空间更适合进行颜色分割，因为它将颜色和亮度分离，使得基于颜色的分割更加容易。
    L_limit 和 U_limit: 这两个NumPy数组分别定义了HSV颜色空间中的下界和上界。
        L_limit 是颜色范围的下限，而 U_limit 是上限。
        只有位于这两个边界之间的颜色值才会在掩码图像 b_mask 中被保留。
    """
    b_mask = cv2.inRange(into_hsv, L_limit, U_limit)  # 颜色分割 白色为检测出的匹配颜色
    """
    cv2.GaussianBlur: 这个函数对图像 b_mask 应用高斯模糊。
        高斯模糊是一种图像平滑技术，通过将图像中的每个像素值替换为邻域内的加权平均值来减少图像噪声和细节。
    (9, 9): 这是高斯模糊的核大小，表示应用模糊时考虑的像素范围。
        较大的核大小会产生更明显的模糊效果，但也可能会过度模糊图像中的重要特征。
    0: 这是高斯核的标准差，在这种情况下设置为0，意味着让OpenCV自动从核大小计算标准差。
    """
    gauss_img = cv2.GaussianBlur(b_mask, (9, 9), 0)  # 高斯模糊
    """
    cv2.medianBlur: 这个函数对图像 gauss_img 应用中值滤波。
        中值滤波是一种非线性的图像去噪方法，它将图像中每个像素的值替换为其邻域内的中值，
        有助于去除椒盐噪声（salt-and-pepper noise）并保留边缘信息。
    9: 这是中值滤波的核大小，与高斯模糊中的核大小相同，表示在计算每个像素的中值时考虑的像素范围。
    """
    media_img = cv2.medianBlur(gauss_img, 9)  # 中值滤波

    kernel = np.ones((5, 5), np.uint8)  # 创建一个5x5的全1矩阵
    # cv2.morphologyEx: 这个函数执行各种形态学操作，如腐蚀、膨胀、开运算和闭运算。
    # 开运算：先腐蚀后膨胀，用于去除噪声，断开物体之间的连接
    opening = cv2.morphologyEx(media_img, cv2.MORPH_OPEN, kernel)
    # 闭运算：先膨胀后腐蚀，用于填充前景物体中的小洞，连接物体边缘
    closed = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)
    # threshold 函数返回两个值，第一个是阈值，第二个是二值化后的图像。[1] 表示我们需要的是第二个返回值。
    thresh = cv2.threshold(closed, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]  # 二值化处理
    sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))  # 返回指定形状和尺寸的结构元素
    # 二值化后又进行开运算和闭运算
    opening2 = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
    thresh = cv2.morphologyEx(opening2, cv2.MORPH_CLOSE, sqKernel)

    """
    检测二值图像中的所有轮廓，并在原始视频帧的副本上以蓝色线条绘制这些轮廓。
    这样做可以帮助识别和分析图像中的特定形状或对象。
    通过绘制轮廓，可以直观地看到图像中物体的边界。这种方法常用于图像分割、目标检测和特征提取等任务。
    """
    # threshCnts是一个列表，其中包含检测到的每个轮廓的点集，
    # hierarchy提供了关于轮廓的层级信息，例如哪些轮廓是嵌套的，哪些是相互连接的
    # cv2.findContours 函数用于检测图像中的轮廓
    threshCnts, hierarchy = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)  # 获取颜色区域轮廓
    cnts = threshCnts
    # 这一次的检测结果是否有效
    isTrue = False
    # 如果检测到至少一个轮廓
    if len(cnts) > 0:
        # 复制原始帧 frame，以便在复制的图像上绘制轮廓，而不改变原始图像
        cur_img = frame.copy()
        # 绘制轮廓
        cv2.drawContours(cur_img, cnts, -1, (0, 0, 255), 3)  # 绘制识别到的颜色条的轮廓（不是填充，也可以选择填充，但这是仅绘轮廓）
    # 处理图像中检测到的轮廓，并找到其中近且面积大的轮廓
    if len(cnts) > 0:  # 轮廓个数大于0
        s = []  # s 用于存储每个轮廓的外接矩形面积和其他数据
        max_index = 0
        # 对轮廓进行排序
        # cnts 是排序后的轮廓列表。boundingRects 是每个轮廓的外接矩形列表
        (cnts, boundingRects) = contours.sort_contours(cnts)

        # 如果前一帧数有效，则进行选择近且面积大的轮廓
        if pre_isTrue:
            # 遍历所有轮廓
            for i, cnt in enumerate(cnts):
                x, y, w, h = boundingRects[i][0], boundingRects[i][1], boundingRects[i][2], boundingRects[i][3]
                mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                # 贺·为解决偏移现象引入与上一帧的距离·在里面存入下标，面积，中心点坐标，与上一帧的距离
                s.append((i, cv2.contourArea(cnt), mid_x, mid_y,
                          np.sqrt((pre_centerP[0] - mid_x) ** 2 + (pre_centerP[1] - mid_y) ** 2)))

            # 先按距离排序
            s.sort(key=lambda x: x[4], reverse=False)

            ans_areas = []  # 存放可能的目标区域

            # 先将最近的一个轮廓加入
            ans_areas.append(s[0])

            # 一遍遍扩散出去
            for ans_area in ans_areas:
                # 循环遍历所有轮廓，将符合扩散距离的轮廓加入
                for i in s:
                    if ans_area[4] + max_l >= i[4] >= ans_area[4] - max_l:
                        if i not in ans_areas:
                            ans_areas.append(i)
            # 选择可能目标区域面积最大的轮廓
            max_index = max(ans_areas, key=lambda x: x[1])[0]
            # 如果选择的轮廓的宽和高都大于10·则认为是有效的
            if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                maxArea = boundingRects[max_index]
                x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                mid_x = x + w // 2
                mid_y = y + h // 2
                # 将中心点坐标存储到 centerP 列表中
                centerP[0] = mid_x
                centerP[1] = mid_y
                isTrue = True

                # 画矩形，颜色固定为绿色
                res = cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 4)

                text = "(" + str(mid_x) + "," + str(mid_y) + ")"
                # 绘制中心点圆圈，(mid_x, mid_y)为圆心的坐标，即矩形的中心点，黄色，6为圆圈半径，thickness为圆圈粗细
                cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                # 在图像上用文本显示中心点坐标
                cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
            # 如果检测到的轮廓过小，或者没有检测到轮廓
            else:
                ShareInfo.logger.warning("水平画面中没有目标区域！")

                # 使用logger打印详细的调试信息
                x, y, w, h = boundingRects[max_index][0], boundingRects[max_index][1], boundingRects[max_index][2], boundingRects[max_index][3]
                mid_x = x + w // 2
                mid_y = y + h // 2
                ShareInfo.logger.warning(f"水平检测到的轮廓数量: {len(cnts)}, 选择的矩形信息（mid_x,mid_y,w,h）: {mid_x, mid_y, w, h}")

                ShareInfo.logger.warning(f"(下标, 面积, mid_x, mid_y, 与上一帧的距离)：")
                # 输出所有轮廓信息
                for i in s:
                    ShareInfo.logger.warning(f"水平轮廓信息: {i}")

                ShareInfo.logger.warning("-------------------")

                # 输出可能目标区域的信息
                for i in ans_areas:
                    ShareInfo.logger.warning(f"水平可能的目标区域信息: {i}")

                centerP = pre_centerP
                maxArea = pre_maxArea
                isTrue = False

        # 如果前一帧无效，则选择面积最大的轮廓
        else:
            # 找到面积最大的轮廓，获取其索引
            for cnt in cnts:
                s.append(cv2.contourArea(cnt))
            max_index = s.index(max(s))
            # 避免将过小的轮廓误认为是目标轮廓
            if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                # 获取最大轮廓的外接矩形
                maxArea = boundingRects[max_index]
                # 矩形框：左上角坐标 宽高
                x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                # 将中心点坐标存储到 centerP 列表中
                centerP[0] = mid_x
                centerP[1] = mid_y
                isTrue = True

                # 画矩形，颜色固定为绿色
                res = cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 4)

                text = "(" + str(mid_x) + "," + str(mid_y) + ")"
                # 绘制中心点圆圈，(mid_x, mid_y)为圆心的坐标，即矩形的中心点，黄色，6为圆圈半径，thickness为圆圈粗细
                cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                # 在图像上用文本显示中心点坐标
                cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
            # 如果检测到的轮廓过小，或者没有检测到轮廓
            else:
                ShareInfo.logger.warning("水平画面中没有颜色区域！")
                centerP = pre_centerP
                maxArea = pre_maxArea
                isTrue = False
    else:  # 未识别出轮廓
        ShareInfo.logger.warning("水平画面中没有颜色区域！")
        centerP = pre_centerP
        maxArea = pre_maxArea
        isTrue = False
        # 也可以画颜色矩形区域，画的会是上一帧，但是什么都不画就能让用户知道已经识别不出颜色

    return frame, centerP, maxArea, isTrue


def match2(frame, centerP, maxArea, pre_centerP, pre_maxArea, pre_isTrue, max_l):
    if max_l < min_max_l:
        max_l = min_max_l
    into_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # 阈值选择
    from window import color_limit2
    lower_limit = [color_limit2[0], 43, 46]
    high_limit = [color_limit2[1], 255, 255]

    L_limit = np.array(lower_limit)
    U_limit = np.array(high_limit)
    # 双阈值化操作图像
    b_mask = cv2.inRange(into_hsv, L_limit, U_limit)  # 白色为检测出的匹配颜色

    gauss_img = cv2.GaussianBlur(b_mask, (9, 9), 0)
    media_img = cv2.medianBlur(gauss_img, 9)

    kernel = np.ones((5, 5), np.uint8)
    opening = cv2.morphologyEx(media_img, cv2.MORPH_OPEN, kernel)
    closed = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)

    thresh = cv2.threshold(closed, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    opening2 = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
    thresh = cv2.morphologyEx(opening2, cv2.MORPH_CLOSE, sqKernel)
    threshCnts, hierarchy = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = threshCnts
    isTrue = False
    if len(cnts) > 0:  # 有轮廓才进行画
        cur_img = frame.copy()
        cv2.drawContours(cur_img, cnts, -1, (0, 0, 255), 3)  # 绘制轮廓（不是填充，也可以选择填充，但这是仅绘轮廓）

        # 处理图像中检测到的轮廓，并找到其中近且面积大的轮廓
    if len(cnts) > 0:  # 轮廓个数大于0

        s = []  # s 用于存储每个轮廓的外接矩形面积
        max_index = 0
        # 对轮廓进行排序
        # cnts 是排序后的轮廓列表。boundingRects 是每个轮廓的外接矩形列表
        (cnts, boundingRects) = contours.sort_contours(cnts)

        if pre_isTrue:
            # 遍历所有轮廓
            for i, cnt in enumerate(cnts):
                x, y, w, h = boundingRects[i][0], boundingRects[i][1], boundingRects[i][2], boundingRects[i][3]
                mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                # 贺·为解决偏移现象引入与上一帧的距离
                s.append((i, cv2.contourArea(cnt), mid_x, mid_y,
                          np.sqrt((pre_centerP[0] - mid_x) ** 2 + (pre_centerP[1] - mid_y) ** 2)))  # 计算每个轮廓的面积和与上一帧的距离

            # 按距离排序
            s.sort(key=lambda x: x[4], reverse=False)

            ans_areas = []  # 存放目标区域

            ans_areas.append(s[0])
            # max_l = np.sqrt(pre_maxArea[2] ** 2 + pre_maxArea[3] ** 2)
            for ans_area in ans_areas:
                for i in s:
                    if ans_area[4] + max_l >= i[4] >= ans_area[4] - max_l:
                        if i not in ans_areas:
                            ans_areas.append(i)

            max_index = max(ans_areas, key=lambda x: x[1])[0]

            if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                maxArea = boundingRects[max_index]
                x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                mid_x = x + w // 2
                mid_y = y + h // 2
                # 将中心点坐标存储到 centerP 列表中
                centerP[0] = mid_x
                centerP[1] = mid_y
                isTrue = True

                # 画矩形，颜色固定为绿色
                res = cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 4)

                text = "(" + str(mid_x) + "," + str(mid_y) + ")"
                # 绘制中心点圆圈，(mid_x, mid_y)为圆心的坐标，即矩形的中心点，黄色，6为圆圈半径，thickness为圆圈粗细
                cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                # 在图像上用文本显示中心点坐标
                cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
            else:
                ShareInfo.logger.warning("垂直画面中没有目标区域！")

                # 使用logger打印详细的调试信息
                x, y, w, h = boundingRects[max_index][0], boundingRects[max_index][1], boundingRects[max_index][2], \
                boundingRects[max_index][3]
                mid_x = x + w // 2
                mid_y = y + h // 2
                ShareInfo.logger.warning(
                    f"垂直检测到的轮廓数量: {len(cnts)}, 选择的矩形信息（mid_x,mid_y,w,h）: {mid_x, mid_y, w, h}")

                ShareInfo.logger.warning(f"(下标, 面积, mid_x, mid_y, 与上一帧的距离)：")
                # 输出所有轮廓信息
                for i in s:
                    ShareInfo.logger.warning(f"垂直轮廓信息: {i}")

                ShareInfo.logger.warning("-------------------")

                # 输出可能目标区域的信息
                for i in ans_areas:
                    ShareInfo.logger.warning(f"垂直可能的目标区域信息: {i}")
                centerP = pre_centerP
                maxArea = pre_maxArea
                isTrue = False

        else:
            # 找到面积最大的轮廓，获取其索引
            for cnt in cnts:
                s.append(cv2.contourArea(cnt))
            max_index = s.index(max(s))
            # 避免将过小的轮廓误认为是目标轮廓
            if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                # 获取最大轮廓的外接矩形
                maxArea = boundingRects[max_index]
                # 矩形框：左上角坐标 宽高
                x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                # 将中心点坐标存储到 centerP 列表中
                centerP[0] = mid_x
                centerP[1] = mid_y
                isTrue = True

                # 画矩形，颜色固定为绿色
                res = cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 4)

                text = "(" + str(mid_x) + "," + str(mid_y) + ")"
                # 绘制中心点圆圈，(mid_x, mid_y)为圆心的坐标，即矩形的中心点，黄色，6为圆圈半径，thickness为圆圈粗细
                cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                # 在图像上用文本显示中心点坐标
                cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
            else:
                ShareInfo.logger.warning("垂直画面中没有颜色区域！")
                centerP = pre_centerP
                maxArea = pre_maxArea
                isTrue = False
    else:
        ShareInfo.logger.warning("垂直画面中没有颜色区域！")
        centerP = pre_centerP
        maxArea = pre_maxArea
        isTrue = False

    return frame, centerP, maxArea, isTrue


def matchTrain1(frame, centerP, maxArea, width, height, pre_centerP, pre_maxArea, pre_isTrue, max_l):
    '''
    1280*720:720-360=360,360/2=180 (180,180+360)
            1280-640=640,640/2=320(320,320+640)
    '''
    '''
    电子围栏位置根据艾灸条初始位置设置：第一帧先不画电子围栏，这一帧用于捕获艾灸条位置，捕获到后，进行记录保存
    从第2帧开始：根据第一帧捕获到的位置，每帧画电子围栏
    '''
    # 限定一个最小值
    if max_l < min_max_l:
        max_l = min_max_l
    real_d = 100  # 用于第一帧捕捉摄像头到灸条的距离
    if ShareInfo.camx_h_location == 0 or ShareInfo.camx_w_location == 0:  # 第1帧

        # regionflag变量用于标记特定的颜色区域是否在电子围栏内，如果在，regionflag=1，否则regionflag=0
        regionflag = 0
        # 颜色空间转换
        into_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # 450 20
        # 640 360 200 340
        # 阈值选择
        from window import color_limit1
        if color_limit1[0] < 0:
            color_limit1[0] = 0
        if color_limit1[1] > 180:
            color_limit1[1] = 180
        lower_limit = [color_limit1[0], 43, 46]
        high_limit = [color_limit1[1], 255, 255]

        L_limit = np.array(lower_limit)
        U_limit = np.array(high_limit)
        # 双阈值化操作图像
        b_mask = cv2.inRange(into_hsv, L_limit, U_limit)  # 白色为检测出的匹配颜色

        gauss_img = cv2.GaussianBlur(b_mask, (9, 9), 0)
        media_img = cv2.medianBlur(gauss_img, 9)

        kernel = np.ones((5, 5), np.uint8)
        opening = cv2.morphologyEx(media_img, cv2.MORPH_OPEN, kernel)
        closed = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)

        thresh = cv2.threshold(closed, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        opening2 = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.morphologyEx(opening2, cv2.MORPH_CLOSE, sqKernel)
        threshCnts, hierarchy = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = threshCnts

        if len(cnts) > 0:
            cur_img = frame.copy()
            cv2.drawContours(cur_img, cnts, -1, (0, 0, 255), 3)

        if len(cnts) > 0:
            s = []  # 轮廓外接矩形面积
            max_index = 0
            (cnts, boundingRects) = contours.sort_contours(cnts)
            for cnt in cnts:
                s.append(cv2.contourArea(cnt))

            max_index = s.index(max(s))

            if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                maxArea = boundingRects[max_index]

                x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                mid_x = x + w // 2
                mid_y = y + h // 2
                centerP[0] = mid_x
                centerP[1] = mid_y
                # 艾灸条的像素宽度，焦距，实际宽度
                perwidth = w
                f = 801.54
                real_w = 2.2
                # 摄像头到灸条的距离
                real_d = 10 * (f * real_w) / perwidth
                # 第1帧的艾灸条位置
                ShareInfo.camx_h_location = mid_y
                ShareInfo.camx_w_location = mid_x
                # 把围栏实际宽度转化为像素宽度
                width = width * f / real_d
                height = height * f / real_d
                # print("水平距离",real_d)
                # print("水平宽高", width, height)
                ShareInfo.camx_w1 = int(ShareInfo.camx_w_location - width / 2)
                ShareInfo.camx_w2 = int(ShareInfo.camx_w_location + width / 2)
                ShareInfo.camx_h1 = int(ShareInfo.camx_h_location - height / 2)
                ShareInfo.camx_h2 = int(ShareInfo.camx_h_location + height / 2)

                # 最终识别出的矩形框（艾灸颜色条）
                res = cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 4)

                text = "(" + str(mid_x) + "," + str(mid_y) + ")"

                # 在识别出的颜色条区域画个圆
                cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
                # regionflag = inRegion(width, height, x, y, x + w, y + h)
                regionflag = 1

        else:
            ShareInfo.logger.warning("水平画面中没有颜色区域！")
            centerP = pre_centerP
            maxArea = pre_maxArea
            regionflag = 0

        return frame, centerP, maxArea, regionflag, False, True
    # 贺·第一帧流程不用改，后续帧数加入防偏移
    else:  # 第2帧，第3帧...
        # w1=(1280-width)//2
        # w2=w1+width
        # h1=(720-height)//2
        # h2=h1+height
        # 电子围栏大小超出画面区域怎么办？如果超出，那就以画面大小为界，两者中取小
        over_flag = False  # 电子围栏是否超出画面，因为电子围栏有的边框有宽度，设置了宽度为2，我这取3为阈值
        if ShareInfo.camx_w1 < 3 or ShareInfo.camx_w2 > 1277 or ShareInfo.camx_h1 < 3 or ShareInfo.camx_h2 > 717:
            over_flag = True
            ShareInfo.camx_w1 = ShareInfo.camx_w1 if ShareInfo.camx_w1 >= 3 else 3
            ShareInfo.camx_w2 = ShareInfo.camx_w2 if ShareInfo.camx_w2 <= 1277 else 1277
            ShareInfo.camx_h1 = ShareInfo.camx_h1 if ShareInfo.camx_h1 >= 3 else 3
            ShareInfo.camx_h2 = ShareInfo.camx_h2 if ShareInfo.camx_h2 <= 717 else 717

        # 中心点的位置是固定的，因为画面的大小是固定的
        # roi=frame[h1:h2,w1:w2]
        roi = frame[ShareInfo.camx_h1:ShareInfo.camx_h2, ShareInfo.camx_w1:ShareInfo.camx_w2]
        regionflag = 0
        # 颜色空间转换
        into_hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        # 阈值选择
        from window import color_limit1
        if color_limit1[0] < 0:
            color_limit1[0] = 0
        if color_limit1[1] > 180:
            color_limit1[1] = 180
        lower_limit = [color_limit1[0], 43, 46]
        high_limit = [color_limit1[1], 255, 255]
        L_limit = np.array(lower_limit)
        U_limit = np.array(high_limit)
        # 双阈值化操作图像
        b_mask = cv2.inRange(into_hsv, L_limit, U_limit)  # 白色为检测出的匹配颜色

        gauss_img = cv2.GaussianBlur(b_mask, (9, 9), 0)
        media_img = cv2.medianBlur(gauss_img, 9)

        kernel = np.ones((5, 5), np.uint8)
        opening = cv2.morphologyEx(media_img, cv2.MORPH_OPEN, kernel)
        closed = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)

        thresh = cv2.threshold(closed, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        opening2 = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.morphologyEx(opening2, cv2.MORPH_CLOSE, sqKernel)
        threshCnts, hierarchy = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = threshCnts
        isTrue = False
        cv2.rectangle(frame, (ShareInfo.camx_w1, ShareInfo.camx_h1), (ShareInfo.camx_w2, ShareInfo.camx_h2),
                      (0, 255, 0), 2)  # 根据左上角和右上角画电子围栏

        if len(cnts) > 0:
            cur_img = frame.copy()
            cv2.drawContours(cur_img, cnts, -1, (0, 0, 255), 3)

        if len(cnts) > 0:
            s = []  # 轮廓外接矩形面积
            max_index = 0
            (cnts, boundingRects) = contours.sort_contours(cnts)
            if pre_isTrue:
                # 遍历所有轮廓
                for i, cnt in enumerate(cnts):
                    x, y, w, h = boundingRects[i][0], boundingRects[i][1], boundingRects[i][2], boundingRects[i][3]
                    mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                    mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                    # 贺·为解决偏移现象引入与上一帧的距离
                    s.append((i, cv2.contourArea(cnt), mid_x, mid_y,
                              np.sqrt((pre_centerP[0] - mid_x) ** 2 + (pre_centerP[1] - mid_y) ** 2)))  # 计算每个轮廓的面积和与上一帧的距离

                # 按距离排序
                s.sort(key=lambda x: x[4], reverse=False)

                ans_areas = []  # 存放目标区域

                ans_areas.append(s[0])
                # max_l = np.sqrt((pre_maxArea[2]/2)**2 + (pre_maxArea[3]/2)**2)
                for ans_area in ans_areas:
                    for i in s:
                        if ans_area[4] + max_l >= i[4] >= ans_area[4] - max_l:
                            if i not in ans_areas:
                                ans_areas.append(i)

                max_index = max(ans_areas, key=lambda x: x[1])[0]

                if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                    maxArea = boundingRects[max_index]

                    x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                    mid_x = x + w // 2
                    mid_y = y + h // 2
                    centerP[0] = mid_x
                    centerP[1] = mid_y
                    isTrue = True

                    # 最终识别出的矩形框
                    res = cv2.rectangle(roi, (x, y), (x + w, y + h), (0, 255, 0), 4)

                    text = "(" + str(mid_x) + "," + str(mid_y) + ")"

                    # 在识别出的颜色条区域画个圆
                    cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                    cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
                    # 是否超出电子围栏
                    # regionflag = inRegion(mid_x, mid_y, ShareInfo.camx_w1, ShareInfo.camx_h1, ShareInfo.camx_w2, ShareInfo.camx_h2)
                    regionflag = 1
                else:
                    ShareInfo.logger.warning("水平画面中没有目标区域！")

                    # 使用logger打印详细的调试信息
                    x, y, w, h = boundingRects[max_index][0], boundingRects[max_index][1], boundingRects[max_index][2], \
                    boundingRects[max_index][3]
                    mid_x = x + w // 2
                    mid_y = y + h // 2
                    ShareInfo.logger.warning(
                        f"水平检测到的轮廓数量: {len(cnts)}, 选择的矩形信息（mid_x,mid_y,w,h）: {mid_x, mid_y, w, h}")

                    ShareInfo.logger.warning(f"(下标, 面积, mid_x, mid_y, 与上一帧的距离)：")
                    # 输出所有轮廓信息
                    for i in s:
                        ShareInfo.logger.warning(f"水平轮廓信息: {i}")

                    ShareInfo.logger.warning("-------------------")

                    # 输出可能目标区域的信息
                    for i in ans_areas:
                        ShareInfo.logger.warning(f"水平可能的目标区域信息: {i}")
                    centerP = pre_centerP
                    maxArea = pre_maxArea
                    regionflag = 0
                    isTrue = False
            else:
                # 找到面积最大的轮廓，获取其索引
                for cnt in cnts:
                    s.append(cv2.contourArea(cnt))
                max_index = s.index(max(s))
                # 避免将过小的轮廓误认为是目标轮廓
                if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                    # 获取最大轮廓的外接矩形
                    maxArea = boundingRects[max_index]
                    # 矩形框：左上角坐标 宽高
                    x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                    mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                    mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                    # 将中心点坐标存储到 centerP 列表中
                    centerP[0] = mid_x
                    centerP[1] = mid_y
                    isTrue = True

                    # 最终识别出的矩形框
                    res = cv2.rectangle(roi, (x, y), (x + w, y + h), (0, 255, 0), 4)

                    text = "(" + str(mid_x) + "," + str(mid_y) + ")"

                    # 在识别出的颜色条区域画个圆
                    cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                    cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
                    # 是否超出电子围栏
                    # regionflag = inRegion(mid_x, mid_y, ShareInfo.camx_w1, ShareInfo.camx_h1, ShareInfo.camx_w2, ShareInfo.camx_h2)
                    regionflag = 1
                else:
                    ShareInfo.logger.warning("水平画面中没有颜色区域！")
                    centerP = pre_centerP
                    maxArea = pre_maxArea
                    isTrue = False

        else:
            ShareInfo.logger.warning("水平画面中没有颜色区域！")
            centerP = pre_centerP
            maxArea = pre_maxArea
            regionflag = 0
            isTrue = False

        return frame, centerP, maxArea, regionflag, over_flag, isTrue


def matchTrain2(frame, centerP, maxArea, width, height, pre_centerP, pre_maxArea, pre_isTrue, max_l):
    '''
    1280*720:720-360=360,360/2=180 (180,180+360)
            1280-640=640,640/2=320(320,320+640)
    '''
    # 限定一个最小值
    if max_l < min_max_l:
        max_l = min_max_l
    # 第1帧
    if ShareInfo.camy_h_location == 0 and ShareInfo.camy_w_location == 0:
        regionflag = 0
        into_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # 阈值选择
        from window import color_limit2
        if color_limit2[0] < 0:
            color_limit2[0] = 0
        if color_limit2[1] > 180:
            color_limit2[1] = 180
        lower_limit = [color_limit2[0], 43, 46]
        high_limit = [color_limit2[1], 255, 255]
        L_limit = np.array(lower_limit)
        U_limit = np.array(high_limit)
        # 双阈值化操作图像
        b_mask = cv2.inRange(into_hsv, L_limit, U_limit)  # 白色为检测出的匹配颜色

        gauss_img = cv2.GaussianBlur(b_mask, (9, 9), 0)
        media_img = cv2.medianBlur(gauss_img, 9)

        kernel = np.ones((5, 5), np.uint8)
        opening = cv2.morphologyEx(media_img, cv2.MORPH_OPEN, kernel)
        closed = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)

        thresh = cv2.threshold(closed, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        opening2 = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.morphologyEx(opening2, cv2.MORPH_CLOSE, sqKernel)
        threshCnts, hierarchy = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = threshCnts

        if len(cnts) > 0:
            cur_img = frame.copy()
            cv2.drawContours(cur_img, cnts, -1, (0, 0, 255), 3)

        if len(cnts) > 0:
            s = []  # 轮廓外接矩形面积
            max_index = 0
            (cnts, boundingRects) = contours.sort_contours(cnts)
            for cnt in cnts:
                s.append(cv2.contourArea(cnt))
            max_index = s.index(max(s))

            if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                maxArea = boundingRects[max_index]
                # 灸条颜色条左上角坐标，识别到的颜色条宽和高
                x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                mid_x = x + w // 2
                mid_y = y + h // 2
                centerP[0] = mid_x
                centerP[1] = mid_y
                # 艾灸条的像素宽度，焦距，实际宽度
                perwidth = w
                f = 801.54
                real_w = 2.2
                # 摄像头到灸条的距离
                real_d = 10 * (f * real_w) / perwidth
                # 第1帧的艾灸条位置
                ShareInfo.camy_h_location = mid_y
                ShareInfo.camy_w_location = mid_x
                # 把围栏实际宽度转化为像素宽度
                width = width * f / real_d
                height = height * f / real_d
                # print("垂直距离",real_d)
                # print("垂直宽高",width,height)
                ShareInfo.camy_w1 = int(ShareInfo.camy_w_location - width / 2)
                ShareInfo.camy_w2 = int(ShareInfo.camy_w_location + width / 2)
                ShareInfo.camy_h1 = int(ShareInfo.camy_h_location - height / 2)
                ShareInfo.camy_h2 = int(ShareInfo.camy_h_location + height / 2)

                res = cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 4)

                text = "(" + str(mid_x) + "," + str(mid_y) + ")"

                cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
                # 判断是否在电子围栏内
                # regionflag = inRegion(width, height, x, y, x + w, y + h)
                regionflag = 1
        else:
            ShareInfo.logger.warning("垂直画面中没有颜色区域！")
            centerP = pre_centerP
            maxArea = pre_maxArea
            regionflag = 0

        # 第一帧必须保证艾灸在电子围栏内，所以regionflag赋值为1
        return frame, centerP, maxArea, regionflag, False, True

    # 第2帧及以后帧
    else:
        regionflag = 0
        over_flag = False  # 电子围栏是否超出画面，因为电子围栏有的边框有宽度，设置了宽度为2，我这取3为阈值
        if ShareInfo.camy_w1 < 3 or ShareInfo.camy_w2 > 1277 or ShareInfo.camy_h1 < 3 or ShareInfo.camy_h2 > 717:
            over_flag = True
            ShareInfo.camy_w1 = ShareInfo.camy_w1 if ShareInfo.camy_w1 >= 3 else 3
            ShareInfo.camy_w2 = ShareInfo.camy_w2 if ShareInfo.camy_w2 <= 1277 else 1277
            ShareInfo.camy_h1 = ShareInfo.camy_h1 if ShareInfo.camy_h1 >= 3 else 3
            ShareInfo.camy_h2 = ShareInfo.camy_h2 if ShareInfo.camy_h2 <= 717 else 717

        roi = frame[ShareInfo.camy_h1:ShareInfo.camy_h2, ShareInfo.camy_w1:ShareInfo.camy_w2]
        into_hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        # 阈值选择
        from window import color_limit2
        if color_limit2[0] < 0:
            color_limit2[0] = 0
        if color_limit2[1] > 180:
            color_limit2[1] = 180
        lower_limit = [color_limit2[0], 43, 46]
        high_limit = [color_limit2[1], 255, 255]
        L_limit = np.array(lower_limit)
        U_limit = np.array(high_limit)
        # 双阈值化操作图像
        b_mask = cv2.inRange(into_hsv, L_limit, U_limit)  # 白色为检测出的匹配颜色

        gauss_img = cv2.GaussianBlur(b_mask, (9, 9), 0)
        media_img = cv2.medianBlur(gauss_img, 9)

        kernel = np.ones((5, 5), np.uint8)
        opening = cv2.morphologyEx(media_img, cv2.MORPH_OPEN, kernel)
        closed = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel)

        thresh = cv2.threshold(closed, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        sqKernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        opening2 = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        thresh = cv2.morphologyEx(opening2, cv2.MORPH_CLOSE, sqKernel)
        threshCnts, hierarchy = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = threshCnts
        isTrue = False
        cv2.rectangle(frame, (ShareInfo.camy_w1, ShareInfo.camy_h1), (ShareInfo.camy_w2, ShareInfo.camy_h2),
                      (0, 255, 0), 2)  # 画电子围栏

        if len(cnts) > 0:
            cur_img = frame.copy()
            cv2.drawContours(cur_img, cnts, -1, (0, 0, 255), 3)

        if len(cnts) > 0:
            s = []  # 轮廓外接矩形面积
            max_index = 0
            (cnts, boundingRects) = contours.sort_contours(cnts)
            if pre_isTrue:
                # 遍历所有轮廓
                for i, cnt in enumerate(cnts):
                    x, y, w, h = boundingRects[i][0], boundingRects[i][1], boundingRects[i][2], boundingRects[i][3]
                    mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                    mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                    # 贺·为解决偏移现象引入与上一帧的距离
                    s.append((i, cv2.contourArea(cnt), mid_x, mid_y,
                              np.sqrt((pre_centerP[0] - mid_x) ** 2 + (pre_centerP[1] - mid_y) ** 2)))  # 计算每个轮廓的面积和与上一帧的距离

                # 按距离排序
                s.sort(key=lambda x: x[4], reverse=False)

                ans_areas = []  # 存放目标区域

                ans_areas.append(s[0])
                # max_l = np.sqrt((pre_maxArea[2]/2)**2 + (pre_maxArea[3]/2)**2)
                for ans_area in ans_areas:
                    for i in s:
                        if ans_area[4] + max_l >= i[4] >= ans_area[4] - max_l:
                            if i not in ans_areas:
                                ans_areas.append(i)

                max_index = max(ans_areas, key=lambda x: x[1])[0]

                if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                    maxArea = boundingRects[max_index]
                    # 灸条颜色条左上角坐标，识别到的颜色条宽和高
                    x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[
                        3]  # 这里的x,y是相对位置，相对电子围栏的位置，也就是说以电子围栏的左上角为原点
                    mid_x = x + w // 2
                    mid_y = y + h // 2
                    centerP[0] = mid_x
                    centerP[1] = mid_y
                    isTrue = True

                    res = cv2.rectangle(roi, (x, y), (x + w, y + h), (0, 255, 0), 4)

                    text = "(" + str(mid_x) + "," + str(mid_y) + ")"

                    cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                    cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
                    # 判断是否在电子围栏内
                    # print("{}:{}:{}:{}:{}:{}".format(mid_x, mid_y, ShareInfo.camy_w1, ShareInfo.camy_h1, ShareInfo.camy_w2, ShareInfo.camy_h2))
                    # regionflag = inRegion(mid_x, mid_y, ShareInfo.camy_w1, ShareInfo.camy_h1, ShareInfo.camy_w2, ShareInfo.camy_h2)
                    regionflag = 1
                else:
                    ShareInfo.logger.warning("垂直画面中没有目标区域！")

                    # 使用logger打印详细的调试信息
                    x, y, w, h = boundingRects[max_index][0], boundingRects[max_index][1], boundingRects[max_index][2], \
                        boundingRects[max_index][3]
                    mid_x = x + w // 2
                    mid_y = y + h // 2
                    ShareInfo.logger.warning(
                        f"垂直检测到的轮廓数量: {len(cnts)}, 选择的矩形信息（mid_x,mid_y,w,h）: {mid_x, mid_y, w, h}")

                    ShareInfo.logger.warning(f"(下标, 面积, mid_x, mid_y, 与上一帧的距离)：")
                    # 输出所有轮廓信息
                    for i in s:
                        ShareInfo.logger.warning(f"垂直轮廓信息: {i}")

                    ShareInfo.logger.warning("-------------------")

                    # 输出可能目标区域的信息
                    for i in ans_areas:
                        ShareInfo.logger.warning(f"垂直可能的目标区域信息: {i}")
                    centerP = pre_centerP
                    maxArea = pre_maxArea
                    regionflag = 0
                    isTrue = False
            else:
                # 找到面积最大的轮廓，获取其索引
                for cnt in cnts:
                    s.append(cv2.contourArea(cnt))
                max_index = s.index(max(s))
                # 避免将过小的轮廓误认为是目标轮廓
                if boundingRects[max_index][2] > 10 and boundingRects[max_index][3] > 10:
                    # 获取最大轮廓的外接矩形
                    maxArea = boundingRects[max_index]
                    # 矩形框：左上角坐标 宽高
                    x, y, w, h = maxArea[0], maxArea[1], maxArea[2], maxArea[3]
                    mid_x = x + w // 2  # 计算矩形中心点的 x 坐标
                    mid_y = y + h // 2  # 计算矩形中心点的 y 坐标
                    # 将中心点坐标存储到 centerP 列表中
                    centerP[0] = mid_x
                    centerP[1] = mid_y
                    isTrue = True

                    # 最终识别出的矩形框
                    res = cv2.rectangle(roi, (x, y), (x + w, y + h), (0, 255, 0), 4)

                    text = "(" + str(mid_x) + "," + str(mid_y) + ")"

                    # 在识别出的颜色条区域画个圆
                    cv2.circle(res, (mid_x, mid_y), 6, (255, 255, 0), thickness=8)

                    cv2.putText(frame, text, (0, 700), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 0), 2)  # 中心点坐标
                    # 是否超出电子围栏
                    # regionflag = inRegion(mid_x, mid_y, ShareInfo.camx_w1, ShareInfo.camx_h1, ShareInfo.camx_w2, ShareInfo.camx_h2)
                    regionflag = 1
                else:
                    ShareInfo.logger.warning("垂直画面中没有颜色区域！")
                    centerP = pre_centerP
                    maxArea = pre_maxArea
                    isTrue = False
        else:
            ShareInfo.logger.warning("垂直画面中没有颜色区域！")
            centerP = pre_centerP
            maxArea = pre_maxArea
            regionflag = 0
            isTrue = False

        return frame, centerP, maxArea, regionflag, over_flag, isTrue

# # 判断是否在电子围栏内
# def inRegion(mid_x, mid_y):
#     if x1 <= mid_x <= x2 and y1 <= mid_y <= y2:
#         return 1
#     else:
#         return 0
