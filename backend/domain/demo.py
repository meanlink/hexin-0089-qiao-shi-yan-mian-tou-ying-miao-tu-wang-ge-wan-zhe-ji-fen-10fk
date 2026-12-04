from random import Random

ARCHETYPES=(("intact",2.2,0.5,0.4,0.94),("fold",28.0,1.3,2.2,0.87),("crack",9.0,7.5,8.5,0.32))


def calibration():
    rng=Random(202689)
    for i in range(135):
        category,angle,gap,offset,continuity=ARCHETYPES[i%3]
        yield (f"GRID-REF-{i:03}",round(max(0.2,angle+rng.uniform(-2.5,2.5)),4),
               round(max(0.1,gap+rng.uniform(-0.7,0.7)),4),round(max(0.1,offset+rng.uniform(-1.1,1.1)),4),
               round(min(1,continuity+rng.uniform(-0.08,0.06)),4),category)
