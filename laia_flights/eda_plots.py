"""Static scientific plots for the safe-feature notebook; no fitting occurs here.

Matplotlib is imported only when a figure is requested so serving and fast core
tests do not depend on notebook-only visualization packages.
"""
import numpy as np

from .experiments import extract_rows


def feature_distributions(features, labels, classes, maximum_categories=12, seed=42):
    """Violin plots for numeric features; class proportions for nominal features.

    Violin rendering uses at most 600 seeded points per class. Statistics and
    model fitting still use the entire supplied training sample. Constants or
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


def roc_comparison(candidates, records, labels, classes):
    """Overlay probability-based OvR ROC curves on identical validation rows."""
    import matplotlib.pyplot as plt
    from sklearn.metrics import roc_auc_score, roc_curve
    fig, axes = plt.subplots(1,len(classes),figsize=(15,4.5),layout='constrained')
    for name,predictor in candidates.items():
        probabilities = []
        size = predictor.config['max_batch_size']
        for start in range(0,len(records),size):
            probabilities.extend(predictor.predict_proba(records[start:start+size]))
        probabilities = np.asarray(probabilities)
        for i,(label,ax) in enumerate(zip(classes,axes)):
            target = np.asarray(labels)==label
            if not target.any() or target.all():
                continue
            fpr,tpr,_ = roc_curve(target,probabilities[:,i])
            score = roc_auc_score(target,probabilities[:,i])
            ax.plot(fpr,tpr,label=f'{name}: {score:.3f}')
    for label,ax in zip(classes,axes):
        ax.plot([0,1],[0,1],'k--',linewidth=.8)
        ax.set(title=f'{label} vs rest',xlabel='False positive rate',ylabel='True positive rate')
        ax.legend(fontsize=7,loc='lower right')
    return fig


def projection_diagnostics(predictor, train_rows, train_labels, validation_rows, validation_labels):
    """Return fitted PCA spectrum/loadings and train/validation projection plots.

    PCA/LDA here project only the numeric branch. Categorical features still
    reach the classifier through its separate fitted encoder, outside this view.
    """
    import matplotlib.pyplot as plt
    representation = predictor.estimator.steps[0][1]
    projection = representation.projection_
    figures = {}
    if projection is None:
        return figures
    if representation.mode == 'pca':
        ratio = projection.explained_variance_ratio_
        fig,axes = plt.subplots(1,2,figsize=(11,4),layout='constrained')
        axes[0].bar(range(1,len(ratio)+1),ratio)
        axes[0].set(title='Training PCA scree',xlabel='Component',ylabel='Explained variance ratio')
        axes[1].plot(range(1,len(ratio)+1),np.cumsum(ratio),marker='o')
        axes[1].axhline(.95,color='gray',linestyle='--',label='95% reference')
        axes[1].axvline(representation.dimensions_,color='red',linestyle=':',label='Retained count')
        axes[1].set(xlabel='Component',ylabel='Cumulative explained variance');axes[1].legend()
        figures['scree'] = fig
        count = min(representation.dimensions_,8)
        fig,ax = plt.subplots(figsize=(max(8,len(representation.numeric_)*.65),4),layout='constrained')
        heat = ax.imshow(projection.components_[:count],cmap='coolwarm',aspect='auto',vmin=-1,vmax=1)
        ax.set_xticks(range(len(representation.numeric_)),representation.numeric_,rotation=60,ha='right')
        ax.set_yticks(range(count),[f'PC{i+1}' for i in range(count)])
        ax.set_title('Training PCA loadings — numeric branch');fig.colorbar(heat,ax=ax)
        figures['loadings'] = fig
    fig,axes = plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    for ax,rows,labels,title in zip(axes,[train_rows,validation_rows],
            [train_labels,validation_labels],['Training projection','Validation transform only']):
        values = representation.numeric_transform(extract_rows(rows,predictor.config))
        if values.shape[1] == 0:
            ax.text(.5,.5,'No usable numeric components',ha='center')
            continue
        for label in predictor.config['classes']:
            mask = np.asarray(labels)==label
            ax.scatter(values[mask,0],values[mask,1] if values.shape[1]>1 else np.zeros(mask.sum()),
                       s=10,alpha=.45,label=label)
        ax.set(title=title,xlabel='Component 1',ylabel='Component 2' if values.shape[1]>1 else 'Single component')
        ax.legend(fontsize=7)
    figures['projection'] = fig
    return figures
