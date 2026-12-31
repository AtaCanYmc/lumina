"""Remembers the values of input widgets between starts."""

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QCheckBox, QComboBox, QWidget


def get_value(widget: QWidget):
    if isinstance(widget, QComboBox):
        return widget.currentText()
    if isinstance(widget, QCheckBox):
        return widget.isChecked()
    return widget.value()


def set_value(widget: QWidget, value) -> None:
    if isinstance(widget, QComboBox):
        widget.setCurrentText(value)  # Ignores a text that is not in the list
    elif isinstance(widget, QCheckBox):
        widget.setChecked(value)
    else:
        widget.setValue(value)


def save_values(store: QSettings, widgets: dict[str, QWidget]) -> None:
    for name, widget in widgets.items():
        store.setValue(name, get_value(widget))


def restore_values(store: QSettings, widgets: dict[str, QWidget]) -> None:
    for name, widget in widgets.items():
        if store.contains(name):
            set_value(widget, store.value(name, type=type(get_value(widget))))
