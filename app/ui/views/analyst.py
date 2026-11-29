"""Просмотр итогов двух методов простого ранжирования."""
from PySide6.QtWidgets import QLabel

from ...core.models import Role
from ..widgets import AnimatedTabs
from .base import SplitPage
from .ranking import RankingResults, STRICT_RANKING_TITLE, TIED_RANKING_TITLE


class AnalystPage(SplitPage):
    def __init__(self, state, parent=None):
        super().__init__(state, parent=parent)
        self.add_brand()
        self.add_project_selector()
        self.finish_rail(Role.ANALYST)

        bar, header = self.make_topbar()
        title = QLabel("Итоги ранжирования")
        title.setObjectName("PageTitle")
        header.addWidget(title, 1)
        self.main_v.addWidget(bar)

        self.method_tabs = AnimatedTabs()
        self.strict = RankingResults(state)
        self.tied = RankingResults(state, tied=True)
        self.method_tabs.addTab(self.strict, STRICT_RANKING_TITLE)
        self.method_tabs.addTab(self.tied, TIED_RANKING_TITLE)
        self.main_v.addWidget(self.method_tabs, 1)
        self.reload()

    def reload(self):
        super().reload()
        self.sync_project_box()
        self.strict.reload()
        self.tied.reload()

    def show_method(self, tied: bool):
        self.method_tabs.setCurrentWidget(self.tied if tied else self.strict)
