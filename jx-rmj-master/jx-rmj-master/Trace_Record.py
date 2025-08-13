'''
maxArea存储了该帧的检测目标外接矩形框
包含x,y,w,h四个值
(x,y)代表左上角的值，w表示宽，y表示高度
(x+w,y)右上角
(x,y+h)左下角
(x+w,y+h)右下角
(x+w//2,y+w//2)中心点
'''
from share import ShareInfo

'''
患者躺在x轴，沿着x轴正上方架设相机，沿着z轴正方向在正面假设相机
上方z相机：（x,y)-->（x,-y) x代表目标实际x方向移动，y代表目标实际-y方向移动
正面相机：(x,y)-->（x,-z) x代表目标实际x方向移动，y代表目标实际-z方向移动

左右移动时（实际x变）：上方相机：x变化，y基本不变，x变小-->向左移动  x变大-->向右移动
            正面相机：x变化。y基本不变，x变小-->向左移动 x变大-->向右移动
前后移动时（实际y变）：上方相机：y变化，x基本不变，y变大-->向后移动，y变小-->向前移动
            正面相机：x,y均变化，成像像素面积变了！，向前移动，像素面积增大，向后移动，像素面积减小
上下移动时（实际z变）：上方相机：x,y均变化，向上移动，像素面积增大，向下移动，像素面积减小
                      正面相机：x基本不变，y变化。 y变大-->向下移动。y变小-->向上移动！  
'''
KNOWN_WIDTH = 2.8
KNOWN_HEIGHT = 2.2

# initialize the list of images that we'll be using
focalLength = 801.54


def distance_to_camera(knownWidth, focalLength, pixelWidth=1):
    dist = (knownWidth * focalLength) / pixelWidth
    dist = round(dist)
    return dist


# ?整个项目中好像没用到
def get_trace(maxArea1, maxArea2):
    x1, y1, w1, h1 = maxArea1[0], maxArea1[1], maxArea1[2], maxArea1[3]

    x2, y2, w2, h2 = maxArea2[0], maxArea2[1], maxArea2[2], maxArea2[3]

    center1 = (x1 + w1 // 2, y1 + h1 // 2)
    center2 = (x2 + w2 // 2, y2 + h2 // 2)
    d1 = distance_to_camera(KNOWN_WIDTH, focalLength, w1)
    d2 = distance_to_camera(KNOWN_WIDTH, focalLength, w2)
    sub_depth = d2 - d1
    return center1, center2, sub_depth


# ？整个项目中好像没用到
def get_direction(front_c1, front_c2, front_sub_depth, above_c1, above_c2, above_sub_depth, ):
    # 前置摄像机坐标的变化
    front_sub_x = front_c2[0] - front_c1[0]
    front_sub_y = front_c2[1] - front_c1[1]
    # 上方摄像机坐标的变化
    above_sub_x = above_c2[0] - above_c1[0]
    above_sub_y = above_c2[1] - above_c1[1]

    if abs(front_sub_y) < 10 and abs(above_sub_y) < 10:
        if front_sub_x < 0 and above_sub_x < 0:
            ShareInfo.logger.info("向左移动了")
        elif front_sub_x > 0 and front_sub_y > 0:
            ShareInfo.logger.info("向右移动了")
        else:
            ShareInfo.logger.info("静止!")

    elif abs(above_sub_x) < 10:
        if front_sub_depth > 0:
            ShareInfo.logger.info("向前移动了{}".format(front_sub_depth))
        elif front_sub_depth < 0:
            ShareInfo.logger.info("向后移动了{}".format(front_sub_depth))
        else:
            ShareInfo.logger.info("静止!")
    elif abs(front_sub_x) < 10:
        if above_sub_depth < 0:
            ShareInfo.logger.info("向上移动了{}".format(above_sub_depth))
        elif above_sub_depth > 0:
            ShareInfo.logger.info("向下移动了{}".format(above_sub_depth))
        else:
            ShareInfo.logger.info("静止")
