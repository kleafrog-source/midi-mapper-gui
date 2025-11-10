from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import Qt, QRect, QPoint, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient
import sys


class DJControllerWidget(QWidget):
    """
    Hercules DJ Control Instinct S Widget
    Все элементы интерактивны и отправляют сигналы при нажатии
    """

    # Сигналы для MIDI маппинга
    element_clicked = Signal(str, bool)  # (element_id, active_state)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(1247, 885)
        self.setMaximumSize(1247, 885)

        # Словарь состояний всех элементов
        self.active_elements = {}

        # Определение всех интерактивных элементов с их координатами
        self.elements = self._define_elements()

    def _define_elements(self):
        """Определяет все интерактивные элементы контроллера"""
        elements = {}

        # Левая дека
        # Pitch fader left
        elements['left-pitch'] = {
            'type': 'slider',
            'rect': QRect(50, 55, 92, 24),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(126, 126, 126)
        }

        # Кнопки pitch +/-
        elements['left-minus'] = {
            'type': 'button',
            'rect': QRect(12, 146, 63, 39),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['left-plus'] = {
            'type': 'button',
            'rect': QRect(115, 146, 63, 39),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['left-sync'] = {
            'type': 'button',
            'rect': QRect(65, 222, 63, 39),
            'color_active': QColor(37, 99, 235),
            'color_inactive': QColor(14, 14, 14)
        }

        # Hot Cue кнопки левые
        for i in range(1, 5):
            row = 0 if i <= 2 else 1
            col = (i - 1) % 2
            elements[f'left-{i}'] = {
                'type': 'button',
                'rect': QRect(223 + 8 + col * 103, 47 + 113 + row * 75, 63, 38),
                'color_active': QColor(37, 99, 235),
                'color_inactive': QColor(14, 14, 14)
            }

        # Транспортные кнопки левые
        elements['rew-l'] = {
            'type': 'button',
            'rect': QRect(236, 336, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['forward-l'] = {
            'type': 'button',
            'rect': QRect(336, 336, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['drop-left'] = {
            'type': 'button',
            'rect': QRect(60, 802, 63, 38),
            'color_active': QColor(220, 38, 38),
            'color_inactive': QColor(3, 5, 3)
        }
        elements['playpause-l'] = {
            'type': 'button',
            'rect': QRect(194, 802, 63, 38),
            'color_active': QColor(22, 163, 74),
            'color_inactive': QColor(3, 5, 3)
        }

        # Jog wheel left
        elements['jog-l'] = {
            'type': 'jog',
            'rect': QRect(37, 421, 347, 347),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(190, 190, 190)
        }

        # Центральная секция
        # Кнопки управления браузером
        elements['minus'] = {
            'type': 'button',
            'rect': QRect(410 + 132, 82, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['plus'] = {
            'type': 'button',
            'rect': QRect(410 + 232, 82, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['vinyl'] = {
            'type': 'button',
            'rect': QRect(410 + 132, 145, 63, 38),
            'color_active': QColor(147, 51, 234),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['mode'] = {
            'type': 'button',
            'rect': QRect(410 + 232, 145, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['up-arrow'] = {
            'type': 'button',
            'rect': QRect(410 + 182, 227, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['folder-l'] = {
            'type': 'button',
            'rect': QRect(410 + 88, 270, 63, 38),
            'color_active': QColor(37, 99, 235),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['files-r'] = {
            'type': 'button',
            'rect': QRect(410 + 278, 270, 63, 38),
            'color_active': QColor(37, 99, 235),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['down-arrow'] = {
            'type': 'button',
            'rect': QRect(410 + 184, 313, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }

        # Load кнопки
        elements['earphones-l'] = {
            'type': 'button',
            'rect': QRect(410 + 32, 399, 63, 38),
            'color_active': QColor(37, 99, 235),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['load-a'] = {
            'type': 'button',
            'rect': QRect(410 + 132, 399, 63, 38),
            'color_active': QColor(234, 88, 12),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['load-b'] = {
            'type': 'button',
            'rect': QRect(410 + 232, 399, 63, 38),
            'color_active': QColor(234, 88, 12),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['earphones-r'] = {
            'type': 'button',
            'rect': QRect(410 + 332, 399, 63, 38),
            'color_active': QColor(37, 99, 235),
            'color_inactive': QColor(14, 14, 14)
        }

        # Ручки (knobs)
        for side, x_offset in [('l', 22), ('r', 345)]:
            for knob, y_offset in [('treble', 74), ('middle', 192), ('bass', 313)]:
                elements[f'{knob}-{side}'] = {
                    'type': 'knob',
                    'rect': QRect(410 + x_offset, y_offset, 62, 62),
                    'color_active': QColor(59, 130, 246),
                    'color_inactive': QColor(25, 25, 25)
                }

        # Фейдеры
        elements['fader-l'] = {
            'type': 'fader',
            'rect': QRect(410 + 33, 570, 76, 59),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(44, 44, 44)
        }
        elements['fader-r'] = {
            'type': 'fader',
            'rect': QRect(410 + 319, 492, 76, 59),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(44, 44, 44)
        }
        elements['crossfader'] = {
            'type': 'crossfader',
            'rect': QRect(410 + 186, 745, 38, 88),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(74, 74, 76)
        }

        # Правая дека
        # Pitch fader right
        elements['right-pitch'] = {
            'type': 'slider',
            'rect': QRect(836 + 50, 55, 92, 24),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(126, 126, 126)
        }

        # Кнопки pitch +/-
        elements['right-minus'] = {
            'type': 'button',
            'rect': QRect(836 + 12, 146, 63, 39),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['right-plus'] = {
            'type': 'button',
            'rect': QRect(836 + 115, 146, 63, 39),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['right-sync'] = {
            'type': 'button',
            'rect': QRect(836 + 65, 222, 63, 39),
            'color_active': QColor(37, 99, 235),
            'color_inactive': QColor(14, 14, 14)
        }

        # Hot Cue кнопки правые
        for i in range(1, 5):
            row = 0 if i <= 2 else 1
            col = (i - 1) % 2
            elements[f'right-{i}'] = {
                'type': 'button',
                'rect': QRect(836 + 12 + col * 103, 47 + 115 + row * 75, 63, 38),
                'color_active': QColor(37, 99, 235),
                'color_inactive': QColor(14, 14, 14)
            }

        # Транспортные кнопки правые
        elements['rew-r'] = {
            'type': 'button',
            'rect': QRect(836 + 13, 336, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['forward-r'] = {
            'type': 'button',
            'rect': QRect(836 + 113, 336, 63, 38),
            'color_active': QColor(107, 114, 128),
            'color_inactive': QColor(14, 14, 14)
        }
        elements['drop-right'] = {
            'type': 'button',
            'rect': QRect(836 + 155, 802, 63, 38),
            'color_active': QColor(220, 38, 38),
            'color_inactive': QColor(3, 5, 3)
        }
        elements['playpasue-r'] = {
            'type': 'button',
            'rect': QRect(836 + 289, 802, 63, 38),
            'color_active': QColor(22, 163, 74),
            'color_inactive': QColor(3, 5, 3)
        }

        # Jog wheel right
        elements['jog-r'] = {
            'type': 'jog',
            'rect': QRect(836 + 41, 414, 347, 347),
            'color_active': QColor(59, 130, 246),
            'color_inactive': QColor(190, 190, 190)
        }

        return elements

    def paintEvent(self, event):
        """Отрисовка контроллера"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Фон
        painter.fillRect(self.rect(), QColor(15, 15, 15))

        # Левая секция
        painter.fillRect(QRect(0, 0, 410, 885), QColor(15, 15, 15))

        # Центральная секция (серая)
        painter.fillRect(QRect(410, 0, 426, 841), QColor(234, 234, 236, 222))

        # Правая секция
        painter.fillRect(QRect(836, 0, 411, 885), QColor(15, 15, 15))

        # Отрисовка панелей с эффектами
        self._draw_panels(painter)

        # Отрисовка всех элементов
        for element_id, element_data in self.elements.items():
            is_active = self.active_elements.get(element_id, False)
            self._draw_element(painter, element_id, element_data, is_active)

    def _draw_panels(self, painter):
        """Отрисовка декоративных панелей"""
        panel_color = QColor(24, 24, 24, 189)
        border_color = QColor(158, 139, 139)

        # Левые панели
        panels_left = [
            QRect(23, 114, 187, 274),  # LEFT-lop
            QRect(223, 47, 187, 242),  # Hot-cue-left
        ]

        # Правые панели
        panels_right = [
            QRect(836 + 201, 114, 187, 274),  # RIGHT-lop верх
            QRect(836, 47, 187, 242),  # Hot-cue-right
        ]

        for rect in panels_left + panels_right:
            painter.fillRect(rect, panel_color)
            pen = QPen(border_color, 2)
            painter.setPen(pen)
            painter.drawRoundedRect(rect, 10, 10)

    def _draw_element(self, painter, element_id, element_data, is_active):
        """Отрисовка отдельного элемента"""
        element_type = element_data['type']
        rect = element_data['rect']
        color = element_data['color_active'] if is_active else element_data['color_inactive']

        if element_type == 'button':
            self._draw_button(painter, rect, color, is_active)
        elif element_type == 'jog':
            self._draw_jog(painter, rect, color, is_active)
        elif element_type == 'knob':
            self._draw_knob(painter, rect, color, is_active)
        elif element_type in ['slider', 'fader', 'crossfader']:
            self._draw_slider(painter, rect, color, is_active)

    def _draw_button(self, painter, rect, color, is_active):
        """Отрисовка кнопки"""
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawRoundedRect(rect, 10, 10)

        # Добавить свечение для активных кнопок
        if is_active:
            glow_color = QColor(color)
            glow_color.setAlpha(100)
            painter.setPen(QPen(glow_color, 3))
            painter.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 10, 10)

    def _draw_jog(self, painter, rect, color, is_active):
        """Отрисовка jog wheel"""
        center = rect.center()
        radius = rect.width() // 2

        # Внешний круг
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawEllipse(center, radius, radius)

        # Внутренний темный круг
        inner_radius = int(radius * 0.82)
        painter.setBrush(QBrush(QColor(36, 36, 36)))
        painter.drawEllipse(center, inner_radius, inner_radius)

        # Эффект свечения для активного состояния
        if is_active:
            gradient = QRadialGradient(center, radius)
            glow_color = QColor(color)
            glow_color.setAlpha(80)
            gradient.setColorAt(0, Qt.transparent)
            gradient.setColorAt(0.8, Qt.transparent)
            gradient.setColorAt(1, glow_color)
            painter.setBrush(QBrush(gradient))
            painter.drawEllipse(center, radius, radius)

    def _draw_knob(self, painter, rect, color, is_active):
        """Отрисовка ручки (knob)"""
        center = rect.center()
        radius = rect.width() // 2

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawEllipse(center, radius, radius)

        if is_active:
            # Пульсирующий эффект
            glow_color = QColor(color)
            glow_color.setAlpha(127)
            painter.setBrush(QBrush(glow_color))
            painter.drawEllipse(center, radius, radius)

    def _draw_slider(self, painter, rect, color, is_active):
        """Отрисовка слайдера/фейдера"""
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawRoundedRect(rect, 5, 5)

        if is_active:
            glow_color = QColor(color)
            glow_color.setAlpha(127)
            painter.setPen(QPen(glow_color, 4))
            painter.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 5, 5)

    def mousePressEvent(self, event):
        """Обработка кликов мыши"""
        if event.button() == Qt.LeftButton:
            click_pos = event.pos()

            # Проверка, на какой элемент кликнули
            for element_id, element_data in self.elements.items():
                if element_data['rect'].contains(click_pos):
                    # Переключаем состояние
                    current_state = self.active_elements.get(element_id, False)
                    new_state = not current_state
                    self.active_elements[element_id] = new_state

                    # Отправляем сигнал для MIDI маппинга
                    self.element_clicked.emit(element_id, new_state)

                    # Перерисовываем виджет
                    self.update()
                    break

    def get_element_state(self, element_id):
        """Получить состояние элемента (для MIDI маппинга)"""
        return self.active_elements.get(element_id, False)

    def set_element_state(self, element_id, state):
        """Установить состояние элемента (для MIDI маппинга)"""
        if element_id in self.elements:
            self.active_elements[element_id] = state
            self.update()

    def get_all_states(self):
        """Получить состояния всех элементов"""
        return self.active_elements.copy()

    def reset_all_states(self):
        """Сбросить все состояния"""
        self.active_elements.clear()
        self.update()

    def update_from_midi(self, message):
        """Update the controller state from a MIDI message"""
        # This is a basic mapping, it can be expanded based on the DJ controller's MIDI specification
        element_id = None
        if message['type'] == 'note_on':
            if message['data1'] == 60: # C4, example mapping
                element_id = 'playpause-l'
        elif message['type'] == 'control_change':
            if message['data1'] == 7: # CC 7, example mapping
                element_id = 'fader-l'

        if element_id:
            self.set_element_state(element_id, message['data2'] > 0)
