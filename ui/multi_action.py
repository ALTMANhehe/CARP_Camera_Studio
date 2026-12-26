"""Several effects on one gesture, without touching the camera worker.

binding["effect"] stays the main effect. Extra ones live in
binding["extra_effects"] and are saved with the other bindings.
"""

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtWidgets import QHBoxLayout, QMenu, QToolButton, QWidget

NONE = "(None)"


class GestureForcedEffects(dict):
    """The worker's forced_effects, which also reports gesture-driven extras.

    The dict itself only holds manual (button / API) toggles, so a gesture
    never overwrites them.
    """

    def __init__(self, state):
        super().__init__()
        self._state = state

    def _driven(self):
        st = self._state
        on = set()
        if not st.get("gestures_enabled", True):
            return on
        for g in st.get("gesture_list", []):
            b = st["bindings"].get(g, {})
            extras = b.get("extra_effects")
            if not extras or b.get("effect", NONE) == NONE:
                continue
            if b.get("mode", "hold") == "hold":
                active = st["gesture_state"].get(g, {}).get("pressed")
            else:
                active = st["effect_toggles"].get(g)
            if active:
                on.update(extras)
        return on

    def manual(self, name):
        return super().get(name, False)

    def get(self, name, default=None):
        return name in self._driven() or super().get(name, default)

    def __iter__(self):
        # The worker loops over this to decide which effects to run, so every
        # bound extra is listed (active or not) to let it fade out cleanly.
        names = set(super().keys())
        for b in list(self._state.get("bindings", {}).values()):
            names.update(b.get("extra_effects") or ())
        return iter(names)


class _StayOpenMenu(QMenu):
    """Lets the person tick several items without reopening the menu."""

    def mouseReleaseEvent(self, event):
        action = self.activeAction()
        if action is not None and action.isCheckable():
            action.trigger()
        else:
            super().mouseReleaseEvent(event)


class ActionSplit(QWidget):
    """Split button: [main effect ▾][+] ."""

    def __init__(self, combo, binding, effect_names, set_main):
        super().__init__()
        self.combo, self.binding = combo, binding
        self.effect_names, self.set_main = list(effect_names), set_main

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(1)
        combo.setStyleSheet(
            "QComboBox { border-top-right-radius: 0; border-bottom-right-radius: 0; }")
        combo.setMinimumWidth(130)
        row.addWidget(combo, 1)

        self.plus = QToolButton()
        self.plus.setFixedSize(QSize(34, 28))
        self.plus.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plus.setStyleSheet(
            "QToolButton { background: #59585A; color: #FFFFFF; border: none;"
            " padding: 0; font-size: 15px; font-weight: bold;"
            " border-top-right-radius: 13px; border-bottom-right-radius: 13px; }"
            "QToolButton:hover, QToolButton:focus { background: #838283; }")
        self.plus.clicked.connect(self._open_menu)
        row.addWidget(self.plus)

        combo.currentTextChanged.connect(self._on_main_changed)
        self._refresh()

    def _extras(self):
        main = self.binding.get("effect", NONE)
        return [e for e in self.binding.get("extra_effects") or []
                if e in self.effect_names and e != main]

    def _on_main_changed(self, text):
        extras = [e for e in self._extras() if e != text]
        if text == NONE and extras:
            # keep the remaining actions: the first one becomes the main one
            text = extras.pop(0)
            self.combo.blockSignals(True)
            self.combo.setCurrentText(text)
            self.combo.blockSignals(False)
        self.set_main(text)
        self.binding["extra_effects"] = extras
        self._refresh()

    def _toggle(self, name, on):
        main = self.binding.get("effect", NONE)
        if on and main == NONE:
            self.combo.setCurrentText(name)  # first tick becomes the main effect
            return
        if not on and name == main:
            self.combo.setCurrentText(NONE)
            return
        extras = [e for e in self._extras() if e != name]
        if on:
            extras.append(name)
        self.binding["extra_effects"] = extras  # new list: worker reads it live
        self._refresh()

    def _open_menu(self):
        menu = _StayOpenMenu(self)
        menu.addSection("Run on this gesture")
        main, extras = self.binding.get("effect", NONE), self._extras()
        for name in self.effect_names:
            action = menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(name == main or name in extras)
            action.toggled.connect(lambda on, n=name: self._toggle(n, on))
        menu.exec(self.plus.mapToGlobal(self.plus.rect().bottomLeft()))
        menu.deleteLater()

    def _refresh(self):
        extras = self._extras()
        self.plus.setText(f"+{len(extras)}" if extras else "+")
        if extras:
            tip = "Also runs: " + ", ".join(extras)
        else:
            tip = "Add another action to this gesture"
        self.plus.setToolTip(tip)
        self.plus.setAccessibleName(tip)
