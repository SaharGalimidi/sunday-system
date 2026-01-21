"""
EtherealPod Operator - Manages self-healing pods with security and persistence support.
Uses Kopf framework for Kubernetes operator functionality.
"""
import kopf
from kubernetes import client, config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('etherealpod-operator')

# Try to load in-cluster config, fall back to kubeconfig for local development
try:
    config.load_incluster_config()
    logger.info("Loaded in-cluster config")
except config.ConfigException:
    config.load_kube_config()
    logger.info("Loaded kubeconfig")

v1 = client.CoreV1Api()
custom_api = client.CustomObjectsApi()

GROUP = 'sunday.io'
VERSION = 'v1'
PLURAL = 'etherealpods'


def build_pod_spec(
    name: str, namespace: str, spec: dict, owner_ref: dict
) -> client.V1Pod:
    """Build a Pod spec from EtherealPod spec with security and volume support."""

    # Container ports
    container_ports = None
    if spec.get('ports'):
        container_ports = [
            client.V1ContainerPort(container_port=p['containerPort'])
            for p in spec['ports']
        ]

    # Environment variables
    env_vars = None
    if spec.get('env'):
        env_vars = [
            client.V1EnvVar(name=e['name'], value=e['value'])
            for e in spec['env']
        ]

    # Security context
    security_context = None
    if spec.get('securityContext'):
        sc = spec['securityContext']
        security_context = client.V1SecurityContext(
            run_as_non_root=sc.get('runAsNonRoot'),
            run_as_user=sc.get('runAsUser'),
            run_as_group=sc.get('runAsGroup'),
            read_only_root_filesystem=sc.get('readOnlyRootFilesystem'),
            allow_privilege_escalation=sc.get('allowPrivilegeEscalation')
        )

    # Volume mounts
    volume_mounts = None
    if spec.get('volumeMounts'):
        volume_mounts = [
            client.V1VolumeMount(
                name=vm['name'],
                mount_path=vm['mountPath']
            )
            for vm in spec['volumeMounts']
        ]

    # Resource limits and requests
    resources = None
    if spec.get('resources'):
        res = spec['resources']
        resources = client.V1ResourceRequirements(
            limits=res.get('limits'),
            requests=res.get('requests')
        )

    # Build container
    container = client.V1Container(
        name=name,
        image=spec['image'],
        image_pull_policy='Never',  # Local images
        ports=container_ports,
        env=env_vars,
        security_context=security_context,
        volume_mounts=volume_mounts,
        resources=resources
    )

    # Volumes
    volumes = None
    if spec.get('volumes'):
        volumes = []
        for vol in spec['volumes']:
            v = client.V1Volume(name=vol['name'])
            if vol.get('persistentVolumeClaim'):
                v.persistent_volume_claim = (
                    client.V1PersistentVolumeClaimVolumeSource(
                        claim_name=vol['persistentVolumeClaim']['claimName']
                    )
                )
            elif vol.get('emptyDir'):
                v.empty_dir = client.V1EmptyDirVolumeSource()
            volumes.append(v)

    # Pod security context (at pod level)
    pod_security_context = None
    if spec.get('securityContext'):
        sc = spec['securityContext']
        pod_security_context = client.V1PodSecurityContext(
            run_as_non_root=sc.get('runAsNonRoot'),
            run_as_user=sc.get('runAsUser'),
            run_as_group=sc.get('runAsGroup'),
            fs_group=sc.get('runAsGroup')  # Use same group for volume access
        )

    return client.V1Pod(
        metadata=client.V1ObjectMeta(
            name=f"{name}-pod",
            namespace=namespace,
            labels={'app': name, 'managed-by': 'etherealpod-operator'},
            owner_references=[client.V1OwnerReference(
                api_version=f"{GROUP}/{VERSION}",
                kind='EtherealPod',
                name=owner_ref['name'],
                uid=owner_ref['uid'],
                controller=True,
                block_owner_deletion=True
            )]
        ),
        spec=client.V1PodSpec(
            containers=[container],
            volumes=volumes,
            security_context=pod_security_context,
            restart_policy='Never'  # We handle restarts via operator
        )
    )


def update_status(
    name: str, namespace: str, phase: str, pod_name: str, restarts: int
):
    """Update EtherealPod status."""
    try:
        custom_api.patch_namespaced_custom_object_status(
            group=GROUP,
            version=VERSION,
            namespace=namespace,
            plural=PLURAL,
            name=name,
            body={
                'status': {'phase': phase, 'podName': pod_name, 'restarts': restarts}
            }
        )
    except Exception as e:
        logger.error(f"Failed to update status for {name}: {e}")


def get_current_restarts(name: str, namespace: str) -> int:
    """Get current restart count from EtherealPod status."""
    try:
        ep = custom_api.get_namespaced_custom_object(
            group=GROUP,
            version=VERSION,
            namespace=namespace,
            plural=PLURAL,
            name=name
        )
        return ep.get('status', {}).get('restarts', 0)
    except Exception:
        return 0


@kopf.on.create(GROUP, VERSION, PLURAL)
def on_create(spec, name, namespace, uid, **kwargs):
    """Handle EtherealPod creation."""
    logger.info(f"Creating EtherealPod {name} in {namespace}")

    pod = build_pod_spec(name, namespace, spec, {'name': name, 'uid': uid})

    try:
        v1.create_namespaced_pod(namespace=namespace, body=pod)
        logger.info(f"Created pod {name}-pod")
        update_status(name, namespace, 'Running', f"{name}-pod", 0)
    except client.ApiException as e:
        if e.status == 409:  # Already exists
            logger.info(f"Pod {name}-pod already exists")
            update_status(name, namespace, 'Running', f"{name}-pod", 0)
        else:
            logger.error(f"Failed to create pod: {e}")
            update_status(name, namespace, 'Error', '', 0)
            raise


@kopf.on.delete(GROUP, VERSION, PLURAL)
def on_delete(name, namespace, **kwargs):
    """Handle EtherealPod deletion."""
    logger.info(f"Deleting EtherealPod {name}")
    try:
        v1.delete_namespaced_pod(name=f"{name}-pod", namespace=namespace)
        logger.info(f"Deleted pod {name}-pod")
    except client.ApiException as e:
        if e.status != 404:
            logger.error(f"Failed to delete pod: {e}")


@kopf.timer(GROUP, VERSION, PLURAL, interval=10.0)
def reconcile(spec, name, namespace, uid, **kwargs):
    """Periodic reconciliation - ensure exactly one pod is running."""
    pod_name = f"{name}-pod"

    try:
        # List pods with matching label
        pods = v1.list_namespaced_pod(
            namespace=namespace,
            label_selector=f"app={name},managed-by=etherealpod-operator"
        )

        running_pods = [
            p for p in pods.items
            if p.status.phase in ('Running', 'Pending')
        ]

        if len(running_pods) == 0:
            # No running pods - recreate
            restarts = get_current_restarts(name, namespace) + 1
            logger.info(
                f"No running pods for {name}, recreating (restart #{restarts})"
            )

            # Clean up any failed/completed pods first
            for pod in pods.items:
                try:
                    v1.delete_namespaced_pod(
                        name=pod.metadata.name, namespace=namespace
                    )
                except Exception:
                    pass

            pod = build_pod_spec(name, namespace, spec, {'name': name, 'uid': uid})
            v1.create_namespaced_pod(namespace=namespace, body=pod)
            update_status(name, namespace, 'Running', pod_name, restarts)

        elif len(running_pods) == 1:
            # Exactly one pod - update status
            pod = running_pods[0]
            restarts = get_current_restarts(name, namespace)
            update_status(name, namespace, pod.status.phase, pod.metadata.name, restarts)

        else:
            # Multiple pods - delete extras
            logger.warning(f"Multiple pods found for {name}, cleaning up")
            for pod in running_pods[1:]:
                try:
                    v1.delete_namespaced_pod(
                        name=pod.metadata.name, namespace=namespace
                    )
                except Exception as e:
                    logger.error(f"Failed to delete extra pod: {e}")

            restarts = get_current_restarts(name, namespace)
            update_status(
                name, namespace, 'Running', running_pods[0].metadata.name, restarts
            )

    except Exception as e:
        logger.error(f"Reconciliation error for {name}: {e}")


if __name__ == '__main__':
    logger.info("Starting EtherealPod Operator")
