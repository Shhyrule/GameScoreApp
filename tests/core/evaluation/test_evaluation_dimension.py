import core.evaluation.evaluation_dimension as ed

def print_all_games(d:ed.EvaluationDimension):
    for line in d.to_lines():
        print(line)

dimension = ed.EvaluationDimension()

dimension.insert_game("DMC1", 0, 0)
print_all_games(dimension)
print()

dimension.insert_and_create_worst_cluster("DMC2", 0)
print_all_games(dimension)
print()

dimension.insert_and_shift_clusters("DMC3", 0, 0)
print_all_games(dimension)
print()

dimension.remove_game("DMC1")
print_all_games(dimension)
print()