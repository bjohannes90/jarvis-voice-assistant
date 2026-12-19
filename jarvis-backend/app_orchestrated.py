"""Optional provider-orchestration API using the secured primary Flask app."""

import asyncio

from flask import jsonify, request

from app import ai_router, app
from task_orchestrator import TaskOrchestrator

orchestrator = TaskOrchestrator()


@app.route('/api/query-orchestrated', methods=['POST'])
def query_orchestrated():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get('text'), str):
        return jsonify({'error': 'text must be a non-empty string'}), 400
    text = data['text'].strip()
    if not text:
        return jsonify({'error': 'text must be a non-empty string'}), 400

    providers = data.get('ai_providers')
    if providers is not None and (
        not isinstance(providers, list)
        or not all(isinstance(provider, str) for provider in providers)
    ):
        return jsonify({'error': 'ai_providers must be a list of provider names'}), 400

    try:
        result = asyncio.run(
            orchestrator.execute_conglomerated_task(
                query=text,
                user_id=data.get('user_id'),
                device=data.get('device'),
                providers=providers,
            )
        )
        return jsonify(result), 200
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 400
    except RuntimeError:
        return jsonify({'error': 'Selected AI providers are unavailable'}), 502


@app.route('/api/multi-action', methods=['POST'])
def multi_action():
    """Reject the unsafe legacy endpoint that accepted model-generated actions."""
    return jsonify({
        'error': 'Raw multi-action execution is disabled',
        'use': '/api/ha/scripts/<approved-script-name>',
    }), 410


@app.route('/api/task-status/<task_id>', methods=['GET'])
def task_status(task_id: str):
    status = orchestrator.get_task_status(task_id)
    if not status:
        return jsonify({'error': 'Task not found'}), 404
    return jsonify(status), 200


@app.route('/api/task-history', methods=['GET'])
def task_history():
    limit = request.args.get('limit', 10, type=int)
    if limit is None or limit < 1 or limit > 100:
        return jsonify({'error': 'limit must be between 1 and 100'}), 400
    history = orchestrator.get_task_history(limit)
    return jsonify({'tasks': history, 'count': len(history)}), 200


@app.route('/api/ai-status', methods=['GET'])
def ai_status():
    return jsonify({
        'providers': [
            {
                'name': name,
                'status': 'active' if provider.available else 'unavailable',
            }
            for name, provider in ai_router.providers.items()
        ],
        'mode': 'provider-routing',
    }), 200
