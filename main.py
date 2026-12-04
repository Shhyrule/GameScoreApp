from core.bootstrap import build_library_service

service = build_library_service()

library = service._library
for genre_id in library._game_genres:
    print(library.get_game_genre(genre_id))
for tag_id in library._game_tags:
    print(library.get_game_tag(tag_id))