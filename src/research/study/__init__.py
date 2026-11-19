"""Study envelope: the shared way research, training and analysis scripts read data, write outputs
and record provenance. See envelope.py for the script pattern, sources.py for `--source` specs,
configs/research/study_envelope.json for limits (3-month corpus window, synthetic defaults)."""
from research.study.envelope import MANIFEST_NAME, WORKFLOWS, StudyRun, StudySpec, run_study, study_parser
from research.study.sources import (StudyData, StudySourceError, add_months, check_window, load_corpus,
                                    load_source, synthetic_bars)

__all__ = ["MANIFEST_NAME", "WORKFLOWS", "StudyRun", "StudySpec", "run_study", "study_parser", "StudyData",
           "StudySourceError", "add_months", "check_window", "load_corpus", "load_source", "synthetic_bars"]
