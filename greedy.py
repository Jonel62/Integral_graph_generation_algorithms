import networkx as nx
import numpy as np
import json
import os
import random
import sys

def fromgraph6(graph6):
    G = nx.from_graph6_bytes(graph6.encode())
    return nx.to_numpy_array(G, dtype=int)

def tograph6(matrix):
    G = nx.from_numpy_array(matrix)
    return nx.to_graph6_bytes(G, header=False).decode().strip()

def is_integral(matrix, tol=1e-8):
    eigvals = np.linalg.eigvalsh(matrix)
    return all(abs(l - round(l)) < tol for l in eigvals)

def objective(matrix, beta=10):
    eigvals = np.real(np.linalg.eigvals(matrix))
    return sum(np.exp(-beta*(l-round(l))**2) for l in eigvals)

def move(matrix, target_edges, tree_edges):
    n=len(matrix)
    edges = sum(matrix[i][j] for i in range(n) for j in range(i+1,n))

    if edges == target_edges:
        ones=[(i,j) for i in range(n) for j in range(i+1,n) if matrix[i][j]==1]
        zeros=[(i,j) for i in range(n) for j in range(i+1,n) if matrix[i][j]==0]
        (i,j)=random.choice(ones)
        while (i,j) in tree_edges:
            (i,j)=random.choice(ones)
        (a,b)=random.choice(zeros)
        matrix[i][j]=matrix[j][i]=0
        matrix[a][b]=matrix[b][a]=1
        return ("swap",(i,j),(a,b))

    if edges < target_edges:
        zeros=[(i,j) for i in range(n) for j in range(i+1,n) if matrix[i][j]==0]
        (i,j)=random.choice(zeros)
        matrix[i][j]=matrix[j][i]=1
        return ("add",(i,j), (0,0))

    else: #edges > target_edges:
        ones=[(i,j) for i in range(n) for j in range(i+1,n) if matrix[i][j]==1]
        (i,j)=random.choice(ones)
        while (i,j) in tree_edges:
            (i,j)=random.choice(ones)
        matrix[i][j]=matrix[j][i]=0
        return ("remove",(i,j), (0,0))



def greedy_algorithm(graph6):
    matrix = fromgraph6(graph6)
    target=objective(matrix)
    edges=find_edges(matrix)
    improved=True
    while improved:
        improved=False
        for i in range(len(matrix)):
            for j in range(i+1,len(matrix)):
                if (i,j) in edges:
                    continue
                old = matrix[i][j]
                matrix[i][j]=1-old
                matrix[j][i]=1-old

                target2 = objective(matrix)
                if target2 < target:
                    target = target2
                    improved = True
                else:
                    matrix[i][j]=old
                    matrix[j][i]=old

    return matrix, target

def revert_changes(matrix, choice, f, s):
    if choice == "swap":
        matrix[f[0], f[1]] = matrix[f[1], f[0]] = 1
        matrix[s[0], s[1]] = matrix[s[1], s[0]] = 0
    elif choice == "add":
        matrix[f[0], f[1]] = matrix[f[1], f[0]] = 0
    else:
        matrix[f[0], f[1]] = matrix[f[1], f[0]] = 1

def randomized_greedy_algorithm(graph6, target_edges, p_accept=0.001, steps=50000):
    matrix = fromgraph6(graph6)
    target=objective(matrix)
    tree_edges=find_edges(matrix)
    for _ in range(steps):
        if is_integral(matrix):
            return matrix, True
        what_move=move(matrix, target_edges, tree_edges)
        target2 = objective(matrix)
        if target2 > target:
            target = target2
        else:
            if random.random() < p_accept:
                if is_integral(matrix):
                    return matrix, True
                target = target2
            else:
                revert_changes(matrix, what_move[0], what_move[1], what_move[2])
    if is_integral(matrix):
        return matrix, True
    return matrix, False

def generate_trees(n):
    g6_trees = [
        nx.to_graph6_bytes(T, header=False).decode().strip()
        for T in nx.generators.nonisomorphic_trees(n)
    ]
    json_list = json.dumps(g6_trees)
    name=str(n)+".json"
    with open(name, "w") as f:
        f.write(json_list)

def find_edges(matrix):
    edges = []
    for i in range(len(matrix)):
        for j in range(i+1, len(matrix[i])):
            if matrix[i][j] == 1:
                edges.append((i, j))
                edges.append((j, i))
    return edges

def get_last(n, k):
    if os.path.exists(str(n)+"_"+str(k)+"_last"+".json"):
        with open(str(n)+"_"+str(k)+"_last"+".json", "r") as f:
            last=json.load(f)
    else:
        with open(str(n)+"_"+str(k)+"_last"+".json", "w") as f:
            f.write("0")
        last=0
    return last

def main(n, k ,is_randomized):
    name=str(n)+".json"
    if not os.path.exists(name):
        generate_trees(n)
    last=get_last(n, k)
    with open(name, "r") as f:
        g6_trees = json.load(f)
    for i in range(last, len(g6_trees)):
        if is_randomized:
            matrix, integral = randomized_greedy_algorithm(g6_trees[i], k)
        else:
            matrix, integral = greedy_algorithm(g6_trees[i])
        if integral:
            print(matrix)
            with open("results_" + str(n) + "_" + str(k) + ".txt", "a") as f:
                f.write(tograph6(matrix)+"\n")
        with open(str(n)+"_"+str(k)+"_last"+".json", "w") as f_last:
            f_last.write(str(i))
    with open(str(n) + "_" + str(k) + "_last" + ".json", "w") as f_last:
        f_last.write(str(0))

if __name__ == "__main__":
    n=int(sys.argv[1]) if len(sys.argv)>1 else 16
    k=int(sys.argv[2]) if len(sys.argv)>2 else 25
    is_randomized = bool(sys.argv[3]) if len(sys.argv)>3 else True
    main(n ,k ,is_randomized)