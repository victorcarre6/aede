from services.recommendations import RecommendationService, build_recommendations


class FakeYTMusic:
    def __init__(self):
        self.search_calls = 0

    def search(self, query, filter, limit):
        self.search_calls += 1
        assert filter == "songs"
        return [{"videoId": "seed", "title": "Seed"}]

    def get_watch_playlist(self, videoId, limit, radio):
        assert (videoId, limit, radio) == ("seed", 25, True)
        return {
            "related": "related-id",
            "tracks": [
                {
                    "videoId": "one",
                    "title": "First",
                    "artists": [{"name": "Artist One"}],
                    "album": {"name": "Album One"},
                    "thumbnails": [{"url": "small"}, {"url": "large"}],
                },
                {
                    "videoId": "two",
                    "title": "Second",
                    "artists": [{"name": "Artist Two"}],
                    "album": {"name": "Album Two"},
                },
            ],
        }

    def get_song_related(self, browse_id):
        assert browse_id == "related-id"
        return [
            {
                "title": "You might also like",
                "contents": [
                    {
                        "videoId": "three",
                        "title": "Related",
                        "artists": [{"name": "Related Artist"}],
                        "album": {"name": "Related Album"},
                    }
                ],
            },
            {
                "title": "Similar artists",
                "contents": [
                    {"title": "Similar One", "thumbnails": [{"url": "artist"}]},
                    {"title": "Similar Two"},
                ],
            },
        ]


def test_build_recommendations_normalizes_three_groups():
    result = build_recommendations(FakeYTMusic(), "Seed", "Seed Artist", "Seed Album")

    assert [item["title"] for item in result["songs"]] == [
        "Related",
        "First",
        "Second",
    ]
    assert [item["title"] for item in result["artists"]] == [
        "Similar One",
        "Similar Two",
    ]
    assert [item["title"] for item in result["albums"]] == [
        "Related Album",
        "Album One",
    ]
    assert result["songs"][1]["cover_url"] == "large"
    assert result["songs"][0]["query"] == "Related Artist - Related"


def test_service_caches_same_seed():
    client = FakeYTMusic()
    service = RecommendationService(lambda: client)

    first = service.get("Seed", "Artist")
    second = service.get("seed", "artist")

    assert first is second
    assert client.search_calls == 1


def test_related_endpoint_is_optional():
    client = FakeYTMusic()
    client.get_song_related = None

    result = build_recommendations(client, "Seed", "Seed Artist")

    assert [item["title"] for item in result["songs"]] == ["First", "Second"]
    assert [item["title"] for item in result["artists"]] == [
        "Artist One",
        "Artist Two",
    ]
