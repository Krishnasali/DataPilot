"""Fit, select and evaluate a small, portable binary classification pipeline."""
from io import BytesIO
import numpy as np
import pandas as pd
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, roc_auc_score, precision_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CONFIG = dict(name="ModelOps", title="Experiment registry", action="Run experiment",
              description="Select regularization on validation data and evaluate the winner on an untouched test split.",
              modes=["Evaluate only", "Register winner", "Log to MLflow"],
              accept=".csv", prompt="Binary label column", query="target")


def dataset(files, label):
    if files:
        df=pd.read_csv(BytesIO(files[0][1]),nrows=20001)
    else:
        x,y=make_classification(n_samples=1200,n_features=6,n_informative=4,n_redundant=1,
                                weights=[.67,.33],class_sep=1.15,random_state=13)
        df=pd.DataFrame(x,columns=[f'x{i}' for i in range(6)])
        df['target']=y
    if label not in df or not 100<=len(df)<=20000 or not 2<=len(df.columns)<=65:
        raise ValueError('Use 100–20,000 rows, 1–64 features and a valid label column.')
    y=df.pop(label)
    x=df.astype(float)
    if not np.isfinite(x).all().all() or not y.isin([0,1]).all() or min(y.sum(),len(y)-y.sum())<20:
        raise ValueError('Supply finite numeric features and at least 20 examples per binary class.')
    return x, y.astype(int)


def portable(model, columns, strength):
    scaler, classifier = model
    return dict(features=list(columns), mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
                weights=classifier.coef_[0].tolist(), intercept=float(classifier.intercept_[0]),
                regularization_c=strength)


def infer(spec, records):
    keys=spec['features']
    if not 1<=len(records)<=5000 or any(set(row)!=set(keys) for row in records):
        raise ValueError('Each row must match the registered features exactly.')
    values=np.array([[record[k] for k in keys] for record in records],dtype=float)
    if not np.isfinite(values).all():
        raise ValueError('Use only finite numbers.')
    z=(values-spec['mean'])/spec['scale']
    logits=z @ spec['weights'] + spec['intercept']
    probabilities=1/(1+np.exp(-np.clip(logits,-700,700)))
    shifts=dict(zip(keys,np.abs(z.mean(axis=0)).round(4).tolist()))
    return dict(probabilities=probabilities.tolist(),mean_shift=shifts,
                drift_flags=[key for key,d in shifts.items() if d>1 and len(records)>=30])


def experiment(x,y):
    # The test fold is never used for hyperparameter selection.
    pool,test,ypool,ytest=train_test_split(x,y,stratify=y,random_state=21,test_size=.2)
    train,val,ytrain,yval=train_test_split(pool,ypool,stratify=ypool,random_state=22,test_size=.25)
    rows=[]
    def pipeline(c):
        return make_pipeline(StandardScaler(), LogisticRegression(C=c,max_iter=500))
    for c in [.001,.01,.1,1.,10.,100.]:
        candidate=pipeline(c).fit(train,ytrain)
        pred=candidate.predict(val)
        rows.append([c,float(f1_score(yval,pred)),float(precision_score(yval,pred,zero_division=0)),
                     float(recall_score(yval,pred))])
    best=max(rows,key=lambda r:r[1])[0]
    model=pipeline(best).fit(pool,ypool)
    scores=model.predict_proba(test)[:,1]
    spec=portable(model,x.columns,best)
    stats=dict(f1=float(f1_score(ytest,scores>=.5)),auc=float(roc_auc_score(ytest,scores)),
               test_count=len(test),train_count=len(pool))
    spec['evaluation']=stats
    return spec,rows


def analyze(files,query,mode):
    x,y=dataset(files,query)
    spec,rows=experiment(x,y)
    stats=spec['evaluation']
    details='Evaluation only. Register the winner to create an immutable local version.'
    if mode=='Register winner':
        from registry import register
        version=register(spec)
        details=f'Registered {version}. Use the API to activate it explicitly.'
    elif mode=='Log to MLflow':
        import mlflow
        mlflow.set_experiment('ModelOps')
        with mlflow.start_run() as run:
            mlflow.log_param('C',spec['regularization_c'])
            mlflow.log_metrics(stats)
            mlflow.log_dict(spec,'model.json')
            details=f'MLflow run {run.info.run_id}'
    return dict(heading='Validation F1 by regularization',summary=details,
                metrics={'Winner C':spec['regularization_c'],'Test F1':round(stats['f1'],3),
                         'Test ROC AUC':round(stats['auc'],3)},
                columns=['C','F1','Precision','Recall'],rows=[[round(v,5) for v in row] for row in rows],
                chart=[[f'C = {r[0]}',round(r[1],5)] for r in rows],
                note='60% training, 20% validation and 20% test. Winner refitted on the first two splits.')
