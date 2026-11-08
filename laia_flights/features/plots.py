"""Static scientific plots for the safe-feature notebook; no fitting occurs here.

Matplotlib is imported only when a figure is requested so serving and fast core
tests do not depend on notebook-only visualization packages.
"""
import numpy as np

def feature_distributions(features, labels, classes, maximum_categories=12, seed=42):
    """Violin plots for numeric features; class proportions for nominal features.

    Violin rendering uses at most 600 seeded points per class. Statistics and
    association analysis still uses the entire supplied training sample. Constants or
    tiny groups use points instead of an undefined kernel-density estimate.
    """
    import matplotlib.pyplot as plt
    rng = np.random.default_rng(seed)
    y = np.asarray(labels)
    figures = {}
    for name in sorted(features[0]):
        values = np.asarray([row[name] for row in features])
        fig, ax = plt.subplots(figsize=(8, 4.5), layout='constrained')
        if isinstance(features[0][name], str):
            categories, counts = np.unique(values, return_counts=True)
            top = sorted(zip(categories, counts), key=lambda item:(-item[1],item[0]))[:maximum_categories]
            groups = [(c, values == c) for c, _ in top]
            if len(categories) > len(top):
                groups.append(('other', ~np.isin(values,[c for c,_ in top])))
            bottom = np.zeros(len(groups))
            for label in classes:
                proportions = [np.mean(y[mask] == label) for _,mask in groups]
                ax.bar(range(len(groups)),proportions,bottom=bottom,label=label)
                bottom += proportions
            ax.set_xticks(range(len(groups)), [f'{c}\n(n={mask.sum()})' for c,mask in groups],
                          rotation=45, ha='right')
            ax.set_ylabel('Within-category class proportion')
            ax.legend(fontsize=8)
        else:
            for position, label in enumerate(classes, 1):
                group = values[y == label].astype(float)
                shown = rng.choice(group, size=min(600,len(group)), replace=False) if len(group) else group
                if len(shown)>1 and np.ptp(shown)>0:
                    ax.violinplot([shown],positions=[position],showmedians=True,showextrema=True)
                elif len(shown):
                    ax.scatter([position],[shown[0]], marker='_',s=180)
            ax.set_xticks(range(1,len(classes)+1),[f'{c}\n(n={(y==c).sum()})' for c in classes])
            ax.set_ylabel(name)
        ax.set_title(name + ' — training sample only')
        figures[name] = fig
    return figures

