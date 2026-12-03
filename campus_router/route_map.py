import matplotlib.pyplot as plt


def draw_route(G, path, out_file=None):
    """Draw path (a list of node ids) over the map image G.graph["image"].

    Saves the picture to out_file if one is given; otherwise shows it in a
    window (plt.show()).

    Returns None.
    """
    img = plt.imread(G.graph["image"])
    plt.imshow(img)

    drawn = set()  

    
    #draw different color if indoor or outdoor 
    for u, v in zip(path, path[1:]):
        type = G[u][v]["type"] 
        color = "orange" if type == "tunnel" else "green"
        plt.plot(
            [G.nodes[u]["x"], G.nodes[v]["x"]],
            [G.nodes[u]["y"], G.nodes[v]["y"]],
            color=color,
            linewidth=3,
            marker="o",
            label=type if type not in drawn else None,
        )
        plt.axis("off")
        drawn.add(type)
        
        
    start, end = path[0], path[-1]
        
    plt.annotate(G.nodes[start]["name"], (G.nodes[start]["x"], G.nodes[start]["y"]))
    plt.annotate(G.nodes[end]["name"], (G.nodes[end]["x"], G.nodes[end]["y"]))    

    
    
    plt.legend()
    if out_file is None: 
        plt.show()
    else: 
        plt.savefig(out_file,bbox_inches="tight")
        
    plt.close()
