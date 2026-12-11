from apis.xhs_creator_apis import XHS_Creator_Apis
from apis.xhs_pc_apis import XHS_Apis


def make_api():
    api = object.__new__(XHS_Apis)
    calls = []

    def fake_post(endpoint, data, proxies=None):
        calls.append((endpoint, data))
        return True, "ok", {"success": True}

    api._post_action = fake_post
    return api, calls


def test_pc_write_actions_map_endpoints():
    api, calls = make_api()
    api.like_note("n1")
    api.unlike_note("n1")
    api.favorite_note("n1")
    api.unfavorite_note("n1")
    api.post_comment("n1", "hi")
    api.reply_comment("n1", "c1", "hi")
    api.delete_comment("n1", "c1")
    api.follow_user("u1")
    api.unfollow_user("u1")
    assert calls == [
        ("/api/sns/web/v1/note/like", {"note_oid": "n1"}),
        ("/api/sns/web/v1/note/dislike", {"note_oid": "n1"}),
        ("/api/sns/web/v1/note/collect", {"note_id": "n1"}),
        ("/api/sns/web/v1/note/uncollect", {"note_ids": "n1"}),
        (
            "/api/sns/web/v1/comment/post",
            {"note_id": "n1", "content": "hi", "at_users": []},
        ),
        (
            "/api/sns/web/v1/comment/post",
            {
                "note_id": "n1",
                "content": "hi",
                "target_comment_id": "c1",
                "at_users": [],
            },
        ),
        (
            "/api/sns/web/v1/comment/delete",
            {"note_id": "n1", "comment_id": "c1"},
        ),
        ("/api/sns/web/v1/user/follow", {"target_user_id": "u1"}),
        ("/api/sns/web/v1/user/unfollow", {"target_user_id": "u1"}),
    ]


def test_creator_delete_note_posts_signed_body():
    api = object.__new__(XHS_Creator_Apis)
    api.base_url = "https://creator.xiaohongshu.com"
    api._note_manager_signed = False
    seen = {}

    def fake_request_params(api_path, data, method, **kwargs):
        seen["api"] = api_path
        seen["data"] = data
        seen["method"] = method
        seen["kwargs"] = kwargs
        return {"h": "v"}, {"a1": "x"}, '{"note_id":"n1"}'

    class Response:
        def json(self):
            return {"success": True, "msg": "ok"}

    class Http:
        def post(self, url, **kwargs):
            seen["url"] = url
            seen["body"] = kwargs["data"]
            return Response()

    api._request_params = fake_request_params
    api.http = Http()
    api._proxies = lambda proxies: None
    success, msg, data = api.delete_note("n1")
    assert success and msg == "ok"
    assert seen["api"] == "/api/galaxy/creator/note/delete"
    assert seen["data"] == {"note_id": "n1"}
    assert seen["method"] == "POST"
    assert seen["url"].endswith("/api/galaxy/creator/note/delete")
    assert seen["body"] == b'{"note_id":"n1"}'
