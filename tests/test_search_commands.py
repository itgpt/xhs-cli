from types import SimpleNamespace

import pytest

from xhs_cli.commands import search as search_cmd
from xhs_cli.errors import UsageError
from xhs_cli.output import Printer


class FakePrinter(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def test_sort_type_mapping_and_call():
    seen = {}

    class Client:
        pc = SimpleNamespace(search_some_note=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            seen["args"] = a
            return []

    args = SimpleNamespace(
        query="q",
        limit=10,
        sort="latest",
        type="video",
        time="week",
        range="followed",
        pos="all",
        geo=None,
        download=False,
        output=None,
    )
    search_cmd.cmd_search_notes(
        args, SimpleNamespace(printer=FakePrinter(), client=Client())
    )
    assert seen["args"][2:7] == (1, 1, 2, 3, 0)


def test_geo_required_for_nearby():
    args = SimpleNamespace(
        query="q",
        limit=1,
        sort="general",
        type="all",
        time="all",
        range="all",
        pos="nearby",
        geo=None,
        download=False,
        output=None,
    )
    with pytest.raises(UsageError):
        search_cmd.cmd_search_notes(
            args,
            SimpleNamespace(printer=FakePrinter(), client=object()),
        )


def test_search_page_uses_single_page_api():
    seen = {}

    class Client:
        pc = SimpleNamespace(search_note=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            seen["args"] = a
            return {"data": {"items": []}}

    args = SimpleNamespace(
        query="q",
        limit=20,
        page=2,
        sort="general",
        type="all",
        time="all",
        range="all",
        pos="all",
        geo=None,
        download=False,
        output=None,
    )
    search_cmd.cmd_search_notes(
        args, SimpleNamespace(printer=FakePrinter(), client=Client())
    )
    assert seen["args"][1] == 2


def test_search_topics_uses_creator_endpoint():
    class Client:
        creator = SimpleNamespace(get_topic=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {"data": {"topic_info_dtos": [{"id": "t1", "name": "美食"}]}}

    p = FakePrinter()
    search_cmd.cmd_search_topics(
        SimpleNamespace(query="美食"),
        SimpleNamespace(printer=p, client=Client()),
    )
    assert p.outputs[0][0]["id"] == "t1"


def test_geo_parsed():
    seen = {}

    class Client:
        pc = SimpleNamespace(search_some_note=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            seen["geo"] = a[7]
            return []

    args = SimpleNamespace(
        query="q",
        limit=1,
        sort="general",
        type="all",
        time="all",
        range="all",
        pos="nearby",
        geo="39.9,116.4",
        download=False,
        output=None,
    )
    search_cmd.cmd_search_notes(
        args, SimpleNamespace(printer=FakePrinter(), client=Client())
    )
    assert seen["geo"] == {"latitude": 39.9, "longitude": 116.4}
