import core.evaluation.game_genre as gg

arpg = gg.GameGenre()
arpg.name = "ARPG"
arpg.main_dimensions = ["RPG"]
arpg.sub_dimensions = ["art", "music"]

aavg = gg.GameGenre()
aavg.name = "AAVG"
aavg.main_dimensions = ["map"]
aavg.sub_dimensions =  ["art", "fight"]

fps = gg.GameTag()
fps.name = "fps"
fps.dimensions = ["gun"]

son_genre = gg.merge_genre(arpg, aavg)
print(f"{son_genre.name}, {son_genre.main_dimensions}, {son_genre.sub_dimensions}")

son_genre = gg.merge_genre_with_tag(arpg, fps)
print(f"{son_genre.name}, {son_genre.main_dimensions}, {son_genre.sub_dimensions}")