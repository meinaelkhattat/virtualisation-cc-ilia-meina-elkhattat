\# TD4 - Kubernetes



\## Connexion et namespace

J'ai installé `kubectl` (v1.36.1) et placé le kubeconfig dans `\~/.kube/config`, qui n'est pas commité. J'ai créé mon namespace `meina` et je l'ai défini comme namespace par défaut avec `kubectl config set-context --current --namespace=meina`.



\## Pod (`pod.yaml`)

J'ai déployé un Pod `kuard` (image kuard:blue, port 8080) et j'y ai accédé avec `kubectl port-forward kuard 8080:8080`.



```mermaid

flowchart LR

&#x20; A\[Navigateur] -->|localhost:8080| B\[kubectl port-forward]

&#x20; B -->|tunnel HTTPS| C\[API Server]

&#x20; C --> D\[Kubelet du noeud]

&#x20; D --> E\[Pod kuard 10.1.0.23:8080]

```



\## ReplicaSet (`replicaset.yaml`)

\*\*Que pouvez-vous observer ?\*\*

Quand j'ai supprimé le Pod `kuard-rs-49q62`, le ReplicaSet a aussitôt recréé un Pod `kuard-rs-lqbf7`, avec un nouveau nom et une nouvelle IP, pour garder 1 réplica. À l'inverse, le Pod créé seul (`kuard`) a disparu sans être recréé.



J'ai aussi observé qu'en cas de perte d'un nœud, le ReplicaSet recrée automatiquement ses Pods sur un autre nœud.



\## Service

`kubectl expose replicaset kuard-rs` crée un Service ClusterIP avec une VIP stable (10.2.13.143:8080). Grâce au selector `app=frontend,soft=kuard`, il cible les Pods du ReplicaSet. Avec 3 réplicas, les Endpoints contiennent automatiquement les 3 IP des Pods.



```mermaid

flowchart LR

&#x20; A\[Navigateur] -->|localhost:8080| B\[kubectl port-forward svc/kuard-rs]

&#x20; B --> S\[Service kuard-rs VIP 10.2.13.143:8080]

&#x20; S --> P1\[Pod 10.1.1.41]

&#x20; S --> P2\[Pod 10.1.1.43]

&#x20; S --> P3\[Pod 10.1.1.44]

```

Remarque : `port-forward svc/...` choisit un seul Pod derrière le Service. La répartition de charge entre les Pods ne s'applique qu'au trafic interne passant par la VIP.



\## Liveness Probe (`pod-liveness.yaml`)

\*\*Que se passe-t-il ?\*\*

Quand j'ai forcé la probe `/healthy` en échec, le kubelet a constaté 3 échecs consécutifs (environ 30 s) et a redémarré le conteneur : RESTARTS est passé de 0 à 1. Après le redémarrage, kuard avait perdu son état (historique de la probe reparti de l'ID 1), mais le Pod a gardé son nom et son IP.



\## Requests \& Limits

\*\*QoS :\*\* `Guaranteed`, car requests = limits pour le CPU et la mémoire. Je l'ai vérifié avec `kubectl get pod kuard-liveness -o yaml`, dans le champ `status.qosClass`.



\*\*Dépassement de la mémoire :\*\* en allouant 500 MiB pour une limite de 128Mi, le conteneur a été tué : `Reason: OOMKilled`, `Exit Code: 137`. Il a ensuite été redémarré (Restart Count = 1). Un dépassement de la limite mémoire tue le conteneur, alors qu'un dépassement de la limite CPU le ralentit seulement (throttling).



Au moment de la création, le Pod est resté en `Pending` (`Insufficient cpu`) jusqu'à ce que le cluster-autoscaler ajoute un nœud. Le scheduler se sert des requests pour placer les Pods.

