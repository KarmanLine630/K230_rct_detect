import time, os, gc, sys
from media.sensor import *
from media.display import *
from media.media import *
import math

from machine import UART
from machine import FPIOA

from machine import FPIOA
fpioa = FPIOA()
#设置pin5为串口2发送管脚
fpioa.set_function(5, fpioa.UART2_TXD)
#设置pin6为串口2接收管脚
fpioa.set_function(6, fpioa.UART2_RXD)


DETECT_WIDTH = 224
DETECT_HEIGHT = 224
LCD_WIDTH = 800
LCD_HEIGHT = 480

#UART: baudrate 115200, 8bits, parity none, one stopbits

uart = UART(UART.UART2, baudrate=115200, bits=UART.EIGHTBITS, parity=UART.PARITY_NONE, stop=UART.STOPBITS_ONE)

def vector_to_angle(x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1
    # 处理零矢量（两点重合）
    if dx == 0 and dy == 0:
        return 0.0
    # 弧度转角度，范围 (-180, 180]
    rad = math.atan2(dy, dx)
    deg = math.degrees(rad)
    # 归一化到 0~360 度
    if deg < 0:
        deg += 360
    return deg

sensor = None

def ALIGN_UP(x, align):
    return ((x + align - 1) // align) * align

def camera_init():
    global sensor
    sensor = Sensor(width=DETECT_WIDTH, height=DETECT_HEIGHT)
    sensor.reset()
    sensor.set_vflip(True)
    sensor.set_hmirror(True)
    sensor.set_framesize(width=DETECT_WIDTH, height=DETECT_HEIGHT)
    sensor.set_pixformat(Sensor.RGB565)
    Display.init(Display.ST7701, width=LCD_WIDTH, height=LCD_HEIGHT, to_ide=True)

    MediaManager.init()
    sensor.run()

def camera_deinit():
    global sensor
    if isinstance(sensor, Sensor):
        sensor.stop()
    Display.deinit()
    os.exitpoint(os.EXITPOINT_ENABLE_SLEEP)
    time.sleep_ms(100)
    MediaManager.deinit()

def main():
    os.exitpoint(os.EXITPOINT_ENABLE)
    camera_is_init = False
    try:
        camera_init()
        camera_is_init = True

        fps = time.clock()
        while True:
            fps.tick()
            os.exitpoint()

            img = sensor.snapshot()

            for r in img.find_rects(threshold=36000):
                # 绘制红色矩形框
                img.draw_rectangle([v for v in r.rect()], color=(255, 0, 0))
                # 绘制绿色角点
                for p in r.corners():
                    img.draw_circle(p[0], p[1], 5, color=(0, 255, 0))

                # 输出矩形中心点
                cx = r.x() + r.w() // 2
                cy = r.y() + r.h() // 2
                print(f"矩形中心点: ({cx}, {cy})")
                uart.write(f"PCEN {cx:03d},{cy:03d}\n")#必须写在这个位置，因为里面的变量必须要先存在（检测到矩形中点）
                rot = int(vector_to_angle(cx, cy, DETECT_WIDTH//2 , DETECT_HEIGHT//2))
                img.draw_keypoints([(cx, cy, rot)], color = (233, 128, 128), size = 15, thickness = 2, fill = False)

                print(r)

            # 显示到 LCD
            img.draw_string_advanced(20, 20, 20, f"FPS: {fps.fps():.2f}", color=(128, 233, 128))
            Display.show_image(img)

            del img
            gc.collect()

            print(f"FPS: {fps.fps():.2f}")

    except KeyboardInterrupt as e:
        print("用户终止: ", e)
    except BaseException as e:
        print(f"异常: {e}")
    finally:
        if camera_is_init:
            print("释放资源...")
            camera_deinit()

if __name__ == "__main__":
    main()
