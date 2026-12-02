"""Ввод ранжирований для выбранного эксперта."""
from PySide6.QtWidgets import QComboBox, QLabel

from ...core.models import Role
from ..widgets import AnimatedTabs
from .base import SplitPage
from .ranking import RankingEditor, STRICT_RANKING_TITLE, TIED_RANKING_TITLE, StrictRankingEditor


class ExpertPage(SplitPage):
    def __init__(self, state, parent=None):
        super().__init__(state, parent=parent)
        self.add_brand()
        self.add_project_selector()
        caption = self.rail_caption("ЭКСПЕРТ")
        self.experts = QComboBox()
        self.experts.setPlaceholderText("Добавьте эксперта")
        caption.setBuddy(self.experts)
        self.experts.currentIndexChanged.connect(self._load_ballots)
        self.rail_v.addWidget(self.experts)
        self.finish_rail(Role.EXPERT)

        bar, header = self.make_topbar()
        title = QLabel("Ввод ранжирований")
        title.setObjectName("PageTitle")
        header.addWidget(title, 1)
        self.main_v.addWidget(bar)

        self.method_tabs = AnimatedTabs()

        self.tied = RankingEditor(state)
        self.method_tabs.addTab(self.tied, TIED_RANKING_TITLE)

        self.strict = StrictRankingEditor(state)
        self.method_tabs.addTab(self.strict, STRICT_RANKING_TITLE)

        self.main_v.addWidget(self.method_tabs, 1)

        self.tied.save_requested.connect(self.save_requested.emit)
        self.tied.results_requested.connect(self.results_requested.emit)
        self.tied.accepted.connect(self._ballot_accepted)

        self.strict.save_requested.connect(self.save_requested.emit)
        self.strict.results_requested.connect(self.results_requested.emit)
        self.strict.accepted.connect(self._ballot_accepted)

        self.reload()

    def reload(self):
        super().reload()
        self.sync_project_box()
        selected = self.experts.currentData()
        self.experts.blockSignals(True)
        self.experts.clear()
        for expert in self.state.project.experts:
            self.experts.addItem(expert.name, expert.id)
        if (index := self.experts.findData(selected)) >= 0:
            self.experts.setCurrentIndex(index)
        elif self.experts.count():
            self.experts.setCurrentIndex(0)
        self.experts.setEnabled(self.experts.count() > 0)
        self.experts.blockSignals(False)
        self._load_ballots()

    def _load_ballots(self):
        expert_id = self.experts.currentData()
        self.tied.reload(expert_id)
        self.strict.reload(expert_id)

    def _ballot_accepted(self):
        # После принятия оценки текущий редактор уже актуален.
        self.dirty = False
