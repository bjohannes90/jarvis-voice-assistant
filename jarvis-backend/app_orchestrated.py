"""Enhanced Jarvis Assistant Backend with Task Orchestration."""

from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import logging
import os
import asyncio
from datetime import datetime

from task_orchestrator import TaskOrchestrator
from utils.logger import setup_logger

# Load environment variables
load_dotenv()

# Setup logging
logger = setup_logger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize task orchestrator
orchestrator = TaskOrchestrator()


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'Jarvis Voice Assistant Backend',
        'version': '2.0',
        'mode': 'orchestrated-conglomeration'
    }), 200


@app.route('/api/query-orchestrated', methods=['POST'])
def query_orchestrated():
    """Main orchestrated query endpoint with conglomerated AI execution.
    
    Expected JSON:
    {
        "text": "Set the living room lights to 50% and tell me the weather",
        "user_id": "user_123",
        "device": "nest_hub_max"
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({'error': 'Missing required field: text'}), 400
        
        query = data.get('text')
        user_id = data.get('user_id', 'unknown')
        device = data.get('device', 'unknown')
        
        logger.info(f"Orchestrated query from {device}: {query}")
        
        # Run async orchestration
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                orchestrator.execute_conglomerated_task(query, user_id, device)
            )
        finally:
            loop.close()
        
        logger.info(f"Query processed successfully: {result.get('task_id')}")
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error processing orchestrated query: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/multi-action', methods=['POST'])
def multi_action():
    """Execute multiple actions simultaneously.
    
    Expected JSON:
    {
        "actions": [
            {"action": "set_light", "entity": "light.living_room", "brightness": 128},
            {"action": "get_weather"},
            {"action": "play_music", "artist": "The Beatles"}
        ]
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'actions' not in data:
            return jsonify({'error': 'Missing required field: actions'}), 400
        
        actions = data.get('actions', [])
        
        # Convert to single query string for orchestrator
        action_desc = ", ".join([a.get('action', 'unknown') for a in actions])
        query = f"Execute these actions: {action_desc}"
        
        logger.info(f"Multi-action execution: {len(actions)} actions")
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(
                orchestrator.execute_conglomerated_task(query)
            )
        finally:
            loop.close()
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error executing multi-action: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/task-status/<task_id>', methods=['GET'])
def task_status(task_id: str):
    """Get status of a specific task."""
    try:
        status = orchestrator.get_task_status(task_id)
        
        if not status:
            return jsonify({'error': f'Task not found: {task_id}'}), 404
        
        return jsonify(status), 200
    except Exception as e:
        logger.error(f"Error getting task status: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/task-history', methods=['GET'])
def task_history():
    """Get recent task history."""
    try:
        limit = request.args.get('limit', 10, type=int)
        history = orchestrator.get_task_history(limit)
        
        return jsonify({
            'tasks': history,
            'count': len(history)
        }), 200
    except Exception as e:
        logger.error(f"Error getting task history: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ha-entities', methods=['GET'])
def ha_entities():
    """Get all Home Assistant entities."""
    try:
        entities = orchestrator.ha_connector.get_all_entities()
        
        return jsonify({
            'entities': entities,
            'total': sum(len(v) for v in entities.values())
        }), 200
    except Exception as e:
        logger.error(f"Error getting HA entities: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ha-automations', methods=['GET'])
def ha_automations():
    """Get all Home Assistant automations."""
    try:
        automations = orchestrator.ha_connector.get_automation_list()
        
        return jsonify({
            'automations': automations,
            'count': len(automations)
        }), 200
    except Exception as e:
        logger.error(f"Error getting HA automations: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/available-plugins', methods=['GET'])
def available_plugins():
    """Get list of available plugins."""
    try:
        plugins = orchestrator.plugin_router.get_available_plugins()
        
        return jsonify({
            'plugins': plugins,
            'count': len(plugins)
        }), 200
    except Exception as e:
        logger.error(f"Error getting plugins: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/ai-status', methods=['GET'])
def ai_status():
    """Get status of all AI providers."""
    try:
        return jsonify({
            'providers': [
                {
                    'name': 'ChatGPT',
                    'status': 'active' if orchestrator.ai_router.chatgpt.available else 'unavailable'
                },
                {
                    'name': 'Claude',
                    'status': 'active' if orchestrator.ai_router.claude.available else 'unavailable'
                },
                {
                    'name': 'Grok',
                    'status': 'active' if orchestrator.ai_router.grok.available else 'unavailable'
                }
            ],
            'mode': 'conglomeration-enabled'
        }), 200
    except Exception as e:
        logger.error(f"Error getting AI status: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    port = int(os.getenv('BACKEND_PORT', 5000))
    debug = os.getenv('DEBUG', 'false').lower() == 'true'
    
    logger.info(f"Starting Jarvis Assistant Backend (Orchestrated Mode) on port {port}")
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug
    )
