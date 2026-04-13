from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.modalview import ModalView
from kivy.uix.slider import Slider
from kivy.graphics import Color, Line, Rectangle, Ellipse
from kivy.uix.widget import Widget
from kivy.clock import Clock
from datetime import datetime
import random
import json
import os

class ChartWidget(Widget):
    def __init__(self, data, chart_type='line', **kwargs):
        super(ChartWidget, self).__init__(**kwargs)
        self.data = data
        self.chart_type = chart_type
        self.bind(pos=self.update_canvas, size=self.update_canvas)
        Clock.schedule_once(self.update_canvas, 0)
    
    def update_canvas(self, *args):
        self.canvas.clear()
        with self.canvas:
            # 背景
            Color(0.95, 0.95, 0.95, 1)
            Rectangle(pos=self.pos, size=self.size)
            
            if not self.data:
                return
            
            # 计算图表区域
            padding = 40
            chart_x = self.x + padding
            chart_y = self.y + padding
            chart_width = self.width - 2 * padding
            chart_height = self.height - 2 * padding
            
            # 绘制坐标轴
            Color(0.3, 0.3, 0.3, 1)
            Line(points=[chart_x, chart_y, chart_x, chart_y + chart_height], width=1)
            Line(points=[chart_x, chart_y, chart_x + chart_width, chart_y], width=1)
            
            # 绘制数据
            max_value = max(self.data.values()) if self.data else 1
            min_value = min(self.data.values()) if self.data else 0
            value_range = max_value - min_value if max_value != min_value else 1
            
            keys = list(self.data.keys())
            n = len(keys)
            
            if self.chart_type == 'line':
                points = []
                for i, key in enumerate(keys):
                    x = chart_x + (i / (n - 1)) * chart_width if n > 1 else chart_x + chart_width / 2
                    y = chart_y + ((self.data[key] - min_value) / value_range) * chart_height
                    points.extend([x, y])
                    
                    # 绘制数据点
                    Color(0.2, 0.6, 1, 1)
                    Ellipse(pos=(x - 4, y - 4), size=(8, 8))
                    Color(1, 1, 1, 1)
                    Ellipse(pos=(x - 2, y - 2), size=(4, 4))
                
                if len(points) >= 4:
                    Color(0.2, 0.6, 1, 1)
                    Line(points=points, width=2)
            
            elif self.chart_type == 'bar':
                bar_width = chart_width / n * 0.6
                for i, key in enumerate(keys):
                    x = chart_x + (i + 0.5) * (chart_width / n) - bar_width / 2
                    bar_height = ((self.data[key] - min_value) / value_range) * chart_height
                    y = chart_y
                    
                    Color(0.2, 0.8, 0.4, 1)
                    Rectangle(pos=(x, y), size=(bar_width, bar_height))

class TimePicker(ModalView):
    def __init__(self, date_str, calendar_widget, **kwargs):
        super(TimePicker, self).__init__(**kwargs)
        self.size_hint = (0.9, 0.7)
        self.title = f'设置 {date_str} 的学习时长'
        self.date_str = date_str
        self.calendar_widget = calendar_widget
        
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        # 小时选择
        hour_layout = BoxLayout(orientation='vertical', size_hint_y=0.4)
        self.hour_label = Label(text='0 小时', font_size='20sp')
        hour_layout.add_widget(self.hour_label)
        self.hour_slider = Slider(min=0, max=23, value=0)
        self.hour_slider.bind(value=self.on_hour_change)
        hour_layout.add_widget(self.hour_slider)
        layout.add_widget(hour_layout)
        
        # 分钟选择
        minute_layout = BoxLayout(orientation='vertical', size_hint_y=0.4)
        self.minute_label = Label(text='0 分钟', font_size='20sp')
        minute_layout.add_widget(self.minute_label)
        self.minute_slider = Slider(min=0, max=59, value=0)
        self.minute_slider.bind(value=self.on_minute_change)
        minute_layout.add_widget(self.minute_slider)
        layout.add_widget(minute_layout)
        
        # 按钮
        btn_layout = BoxLayout(size_hint_y=0.2, spacing=10)
        cancel_btn = Button(text='取消')
        cancel_btn.bind(on_press=self.dismiss)
        confirm_btn = Button(text='确认', background_color=(0.2, 0.8, 0.4, 1))
        confirm_btn.bind(on_press=self.on_confirm)
        btn_layout.add_widget(cancel_btn)
        btn_layout.add_widget(confirm_btn)
        layout.add_widget(btn_layout)
        
        self.add_widget(layout)
    
    def on_hour_change(self, instance, value):
        self.hour_label.text = f'{int(value)} 小时'
    
    def on_minute_change(self, instance, value):
        self.minute_label.text = f'{int(value)} 分钟'
    
    def on_confirm(self, instance):
        hours = int(self.hour_slider.value)
        minutes = int(self.minute_slider.value)
        total_hours = hours + minutes / 60
        
        # 保存到日历的学习数据
        self.calendar_widget.study_data[self.date_str] = round(total_hours, 1)
        self.calendar_widget.save_data()
        self.calendar_widget.create_calendar()
        
        print(f'设置 {self.date_str} 的学习时长: {hours}小时{minutes}分钟')
        self.dismiss()

class CalendarWidget(GridLayout):
    def __init__(self, **kwargs):
        super(CalendarWidget, self).__init__(**kwargs)
        self.cols = 7
        self.spacing = 2
        self.padding = 10
        self.data_file = 'study_data.json'
        self.study_data = self.load_data()
        self.create_calendar()
    
    def load_data(self):
        """加载学习数据"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f'加载数据失败: {e}')
        return {}
    
    def save_data(self):
        """保存学习数据"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.study_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'保存数据失败: {e}')
    
    def create_calendar(self):
        # 清空
        self.clear_widgets()
        
        # 星期标题
        weekdays = ['一', '二', '三', '四', '五', '六', '日']
        for day in weekdays:
            btn = Button(text=day, size_hint_y=None, height=40, disabled=True)
            btn.background_color = (0.8, 0.8, 0.8, 1)
            self.add_widget(btn)
        
        # 获取当前月份的天数
        now = datetime.now()
        year, month = now.year, now.month
        
        # 计算第一天是星期几
        first_day = datetime(year, month, 1)
        start_weekday = first_day.weekday()
        
        # 添加空白
        for _ in range(start_weekday):
            btn = Button(text='', size_hint_y=None, height=50, disabled=True)
            btn.background_color = (0.95, 0.95, 0.95, 1)
            self.add_widget(btn)
        
        # 添加日期
        import calendar
        _, days_in_month = calendar.monthrange(year, month)
        
        for day in range(1, days_in_month + 1):
            date_str = f'{year}-{month:02d}-{day:02d}'
            study_hours = self.study_data.get(date_str, 0)
            
            btn = Button(
                text=f'{day}\n{study_hours}h',
                size_hint_y=None,
                height=60,
                halign='center',
                valign='middle'
            )
            btn.bind(on_press=lambda x, d=date_str: self.on_date_click(d))
            
            # 根据学习时长设置颜色
            if study_hours > 0:
                intensity = min(study_hours / 8, 1)
                btn.background_color = (0.2 + 0.6 * (1 - intensity), 0.8, 0.4, 1)
            else:
                btn.background_color = (1, 1, 1, 1)
            
            self.add_widget(btn)
    
    def on_date_click(self, date_str):
        time_picker = TimePicker(date_str, self)
        time_picker.open()

class HomePage(Screen):
    def __init__(self, **kwargs):
        super(HomePage, self).__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        
        # 标题
        title = Label(
            text='学习时长统计',
            size_hint_y=0.1,
            font_size='24sp',
            bold=True
        )
        layout.add_widget(title)
        
        # 近一周时长曲线
        week_data = self.generate_week_data()
        week_chart = ChartWidget(week_data, chart_type='line', size_hint_y=0.35)
        layout.add_widget(week_chart)
        
        # 日历
        self.calendar_widget = CalendarWidget(size_hint_y=0.55)
        layout.add_widget(self.calendar_widget)
        
        self.add_widget(layout)
    
    def generate_week_data(self):
        """生成近一周的学习数据"""
        days = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        return {day: random.randint(1, 8) for day in days}

class YearStats(Screen):
    def __init__(self, **kwargs):
        super(YearStats, self).__init__(**kwargs)
        layout = BoxLayout(orientation='vertical')
        
        # 标题
        title = Label(
            text='年度统计',
            size_hint_y=0.1,
            font_size='24sp',
            bold=True
        )
        layout.add_widget(title)
        
        # 近一年各月总时长
        month_data = self.generate_month_data()
        month_chart = ChartWidget(month_data, chart_type='bar', size_hint_y=0.45)
        layout.add_widget(month_chart)
        
        # 年度学习建议
        advice_layout = BoxLayout(orientation='vertical', size_hint_y=0.45, padding=20)
        advice_title = Label(
            text='年度学习建议',
            font_size='20sp',
            bold=True,
            size_hint_y=0.15
        )
        advice_layout.add_widget(advice_title)
        
        advice_text = '''
1. 保持每天学习的习惯，建议每天至少学习1小时
2. 合理安排学习时间，避免临时抱佛脚
3. 定期复习所学内容，巩固记忆
4. 尝试不同的学习方法，找到适合自己的方式
5. 设定明确的学习目标，并追踪进度
6. 保持良好的作息，提高学习效率
        '''
        advice_label = Label(
            text=advice_text,
            halign='left',
            valign='top',
            size_hint_y=0.85
        )
        advice_layout.add_widget(advice_label)
        layout.add_widget(advice_layout)
        
        self.add_widget(layout)
    
    def generate_month_data(self):
        """生成年度月份学习数据"""
        months = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
        return {month: random.randint(20, 80) for month in months}

class StudyTimeApp(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(HomePage(name='home'))
        sm.add_widget(YearStats(name='year_stats'))
        
        # 主布局
        main_layout = BoxLayout(orientation='vertical')
        main_layout.add_widget(sm)
        
        # 导航栏
        nav_layout = BoxLayout(size_hint_y=0.1, spacing=2)
        home_btn = Button(text='首页', background_color=(0.2, 0.6, 1, 1))
        home_btn.bind(on_press=lambda x: setattr(sm, 'current', 'home'))
        year_btn = Button(text='年统计', background_color=(0.2, 0.8, 0.4, 1))
        year_btn.bind(on_press=lambda x: setattr(sm, 'current', 'year_stats'))
        nav_layout.add_widget(home_btn)
        nav_layout.add_widget(year_btn)
        main_layout.add_widget(nav_layout)
        
        return main_layout

if __name__ == '__main__':
    StudyTimeApp().run()
