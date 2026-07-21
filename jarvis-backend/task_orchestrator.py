"""Task Orchestrator for unified multi-AI execution."""

import logging
import asyncio
from typing import Dict, List, Any, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json

from ai_routers.multi_ai_router import MultiAIRouter
from connectors.home_assistant_connector import HomeAssistantConnector
from connectors.plugin_router import PluginRouter
from utils.logger import setup_logger

logger = setup_logger(__name__)


class TaskOrchestrator:
    """Orchestrates multi-AI execution with concurrent task distribution."""

    def __init__(self):
        """Initialize task orchestrator."""
        self.ai_router = MultiAIRouter()
        self.ha_connector = HomeAssistantConnector()
        self.plugin_router = PluginRouter()
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.task_history = []
        self.max_history = 100

    async def execute_conglomerated_task(self, query: str, user_id: str = None, device: str = None) -> Dict[str, Any]:
        """Execute task using conglomerated AI with concurrent plugin access.
        
        This orchestrates:
        1. Parse intent and extract sub-tasks
        2. Route sub-tasks to appropriate AIs and plugins
        3. Execute all operations concurrently
        4. Aggregate results into single unified response
        5. Output as single Jarvis voice
        
        Args:
            query: User query
            user_id: User identifier
            device: Device making request
        
        Returns:
            Dict with unified response, actions taken, and status
        """
        task_id = self._generate_task_id()
        start_time = datetime.utcnow()
        
        logger.info(f"[{task_id}] Starting conglomerated task: {query}")
        
        try:
            # Step 1: Parse intent and extract sub-tasks
            intent_analysis = await self._analyze_intent(query)
            
            # Step 2: Identify required plugins/connectors
            required_resources = await self._identify_resources(intent_analysis)
            
            # Step 3: Distribute work across all AIs and plugins concurrently
            concurrent_tasks = await self._create_concurrent_tasks(
                query=query,
                intent_analysis=intent_analysis,
                required_resources=required_resources
            )
            
            # Step 4: Execute all tasks in parallel
            execution_results = await self._execute_concurrent_tasks(concurrent_tasks)
            
            # Step 5: Aggregate results
            aggregated_response = await self._aggregate_results(
                execution_results,
                intent_analysis
            )
            
            # Step 6: Execute Home Assistant actions
            ha_actions = aggregated_response.get('ha_actions', [])
            action_results = await self._execute_ha_actions(ha_actions)
            
            # Compile final response
            final_response = {
                'task_id': task_id,
                'query': query,
                'response': aggregated_response['unified_response'],
                'voice_output': aggregated_response['unified_response'],  # Same as response
                'execution_time': (datetime.utcnow() - start_time).total_seconds(),
                'actions_executed': action_results,
                'ai_contributors': execution_results.get('ai_contributors', []),
                'plugins_used': execution_results.get('plugins_used', []),
                'timestamp': datetime.utcnow().isoformat()
            }
            
            # Store in history
            self._store_task_history(final_response)
            
            logger.info(f"[{task_id}] Task completed successfully")
            return final_response
        
        except Exception as e:
            logger.error(f"[{task_id}] Task failed: {str(e)}")
            return {
                'task_id': task_id,
                'error': str(e),
                'response': f"I encountered an error processing your request: {str(e)}",
                'execution_time': (datetime.utcnow() - start_time).total_seconds(),
                'timestamp': datetime.utcnow().isoformat()
            }

    async def _analyze_intent(self, query: str) -> Dict[str, Any]:
        """Analyze user intent to identify sub-tasks.
        
        Returns intent analysis with:
        - primary_intent: Main action requested
        - sub_intents: Secondary actions
        - entities: Home Assistant entities involved
        - plugins_needed: External plugins/connectors needed
        - complexity: Task complexity (simple, moderate, complex)
        """
        # Use Claude for intent analysis (good at NLU)
        intent_prompt = f"""
        Analyze this user request and extract:
        1. Primary intent (what they want to do)
        2. Sub-intents (secondary actions)
        3. Home Assistant entities mentioned (lights, thermostats, etc.)
        4. Plugins/services needed (weather, calendar, etc.)
        5. Task complexity
        
        User request: "{query}"
        
        Return as JSON:
        {{
            "primary_intent": "...",
            "sub_intents": [...],
            "entities": [...],
            "plugins_needed": [...],
            "complexity": "simple|moderate|complex"
        }}
        """
        
        try:
            response = self.ai_router.chatgpt.query(intent_prompt)
            intent_data = json.loads(response['text'])
            return intent_data
        except:
            # Fallback to simple analysis
            return {
                'primary_intent': 'general_query',
                'sub_intents': [],
                'entities': [],
                'plugins_needed': [],
                'complexity': 'simple'
            }

    async def _identify_resources(self, intent_analysis: Dict[str, Any]) -> Dict[str, List[str]]:
        """Identify required resources (plugins, connectors, HA services)."""
        resources = {
            'ha_services': [],
            'plugins': intent_analysis.get('plugins_needed', []),
            'ai_providers': ['chatgpt', 'claude', 'grok'],  # All participate
            'external_apis': []
        }
        
        # Map entities to HA services
        entity_types = [e.split('.')[0] for e in intent_analysis.get('entities', [])]
        for entity_type in set(entity_types):
            resources['ha_services'].append(entity_type)
        
        return resources

    async def _create_concurrent_tasks(self, query: str, intent_analysis: Dict[str, Any], required_resources: Dict[str, List[str]]) -> List[Tuple[str, str, Any]]:
        """Create concurrent task list for all AIs and plugins.
        
        Returns list of (task_type, task_id, task_params) tuples
        """
        tasks = []
        task_counter = 0
        
        # Task 1: Get responses from all AI providers in parallel
        for ai_provider in ['chatgpt', 'claude', 'grok']:
            tasks.append((
                'ai_query',
                f'ai_{task_counter}',
                {'provider': ai_provider, 'query': query, 'intent': intent_analysis}
            ))
            task_counter += 1
        
        # Task 2: Query each plugin/connector
        for plugin in required_resources.get('plugins', []):
            tasks.append((
                'plugin_query',
                f'plugin_{task_counter}',
                {'plugin': plugin, 'query': query}
            ))
            task_counter += 1
        
        # Task 3: Get Home Assistant entity status
        for entity in intent_analysis.get('entities', []):
            tasks.append((
                'ha_entity_status',
                f'ha_entity_{task_counter}',
                {'entity_id': entity}
            ))
            task_counter += 1
        
        # Task 4: Prepare HA actions
        if intent_analysis.get('primary_intent') in ['control', 'automate', 'set']:
            tasks.append((
                'prepare_ha_actions',
                f'ha_action_{task_counter}',
                {'intent': intent_analysis, 'query': query}
            ))
        
        return tasks

    async def _execute_concurrent_tasks(self, tasks: List[Tuple[str, str, Any]]) -> Dict[str, Any]:
        """Execute all tasks concurrently.
        
        Returns results from all tasks with contributor tracking
        """
        results = {}
        ai_contributors = []
        plugins_used = []
        
        # Create async tasks
        async_tasks = []
        for task_type, task_id, task_params in tasks:
            if task_type == 'ai_query':
                async_tasks.append(
                    self._execute_ai_task(task_id, task_params, results, ai_contributors)
                )
            elif task_type == 'plugin_query':
                async_tasks.append(
                    self._execute_plugin_task(task_id, task_params, results, plugins_used)
                )
            elif task_type == 'ha_entity_status':
                async_tasks.append(
                    self._execute_ha_status_task(task_id, task_params, results)
                )
            elif task_type == 'prepare_ha_actions':
                async_tasks.append(
                    self._execute_ha_action_prep(task_id, task_params, results)
                )
        
        # Execute all tasks concurrently
        if async_tasks:
            await asyncio.gather(*async_tasks, return_exceptions=True)
        
        results['ai_contributors'] = ai_contributors
        results['plugins_used'] = plugins_used
        
        return results

    async def _execute_ai_task(self, task_id: str, params: Dict[str, Any], results: Dict, contributors: List) -> None:
        """Execute AI query task."""
        try:
            provider = params['provider']
            query = params['query']
            
            if provider == 'chatgpt':
                response = await asyncio.to_thread(self.ai_router.chatgpt.query, query)
            elif provider == 'claude':
                response = await asyncio.to_thread(self.ai_router.claude.query, query)
            elif provider == 'grok':
                response = await asyncio.to_thread(self.ai_router.grok.query, query)
            
            results[task_id] = {
                'type': 'ai_response',
                'provider': provider,
                'response': response['text'],
                'confidence': response.get('confidence', 0.8)
            }
            
            contributors.append({
                'provider': provider,
                'confidence': response.get('confidence', 0.8),
                'contribution': 'primary_response'
            })
            
            logger.info(f"[{task_id}] {provider} response received")
        except Exception as e:
            logger.error(f"[{task_id}] AI task failed: {str(e)}")
            results[task_id] = {'type': 'ai_response', 'provider': params['provider'], 'error': str(e)}

    async def _execute_plugin_task(self, task_id: str, params: Dict[str, Any], results: Dict, plugins_used: List) -> None:
        """Execute plugin query task."""
        try:
            plugin = params['plugin']
            query = params['query']
            
            plugin_result = await asyncio.to_thread(
                self.plugin_router.execute,
                plugin,
                query
            )
            
            results[task_id] = {
                'type': 'plugin_response',
                'plugin': plugin,
                'data': plugin_result
            }
            
            plugins_used.append(plugin)
            logger.info(f"[{task_id}] Plugin '{plugin}' executed")
        except Exception as e:
            logger.error(f"[{task_id}] Plugin task failed: {str(e)}")
            results[task_id] = {'type': 'plugin_response', 'plugin': params['plugin'], 'error': str(e)}

    async def _execute_ha_status_task(self, task_id: str, params: Dict[str, Any], results: Dict) -> None:
        """Get Home Assistant entity status."""
        try:
            entity_id = params['entity_id']
            status = await asyncio.to_thread(
                self.ha_connector.get_entity_state,
                entity_id
            )
            
            results[task_id] = {
                'type': 'ha_status',
                'entity_id': entity_id,
                'state': status
            }
            
            logger.info(f"[{task_id}] HA entity {entity_id} status retrieved")
        except Exception as e:
            logger.error(f"[{task_id}] HA status task failed: {str(e)}")
            results[task_id] = {'type': 'ha_status', 'entity_id': params['entity_id'], 'error': str(e)}

    async def _execute_ha_action_prep(self, task_id: str, params: Dict[str, Any], results: Dict) -> None:
        """Prepare Home Assistant actions based on intent."""
        try:
            # Use all AIs to determine best action
            intent = params['intent']
            query = params['query']
            
            action_prompt = f"""
            Based on this user request, what Home Assistant actions should be taken?
            
            Request: "{query}"
            Intent: {json.dumps(intent)}
            
            Return as JSON array of actions:
            [
                {{
                    "service": "light.turn_on",
                    "target": {{ "entity_id": "light.living_room" }},
                    "data": {{ "brightness": 255 }}
                }}
            ]
            """
            
            # Consensus from multiple AIs
            actions = []
            for ai in [self.ai_router.chatgpt, self.ai_router.claude]:
                try:
                    response = await asyncio.to_thread(ai.query, action_prompt)
                    action_data = json.loads(response['text'])
                    actions.extend(action_data)
                except:
                    pass
            
            results[task_id] = {
                'type': 'ha_actions',
                'actions': actions
            }
            
            logger.info(f"[{task_id}] HA actions prepared: {len(actions)} actions")
        except Exception as e:
            logger.error(f"[{task_id}] HA action prep failed: {str(e)}")
            results[task_id] = {'type': 'ha_actions', 'actions': [], 'error': str(e)}

    async def _aggregate_results(self, execution_results: Dict[str, Any], intent_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate results from all AI and plugin executions.
        
        Creates unified response using consensus from multiple sources.
        """
        # Collect all AI responses
        ai_responses = []
        plugin_data = {}
        ha_actions = []
        
        for task_id, result in execution_results.items():
            if result.get('type') == 'ai_response' and 'response' in result:
                ai_responses.append({
                    'provider': result.get('provider'),
                    'text': result.get('response'),
                    'confidence': result.get('confidence', 0.8)
                })
            elif result.get('type') == 'plugin_response' and 'data' in result:
                plugin_data[result.get('plugin')] = result.get('data')
            elif result.get('type') == 'ha_actions' and 'actions' in result:
                ha_actions.extend(result.get('actions', []))
        
        # Create unified response using consensus
        unified_response = await self._create_unified_response(
            ai_responses,
            plugin_data,
            intent_analysis
        )
        
        return {
            'unified_response': unified_response,
            'ha_actions': ha_actions,
            'ai_consensus': len(ai_responses),
            'plugins_data': plugin_data
        }

    async def _create_unified_response(self, ai_responses: List[Dict], plugin_data: Dict, intent_analysis: Dict) -> str:
        """Create unified response from multiple AI responses and plugin data.
        
        Uses Claude as the synthesis AI to create one coherent Jarvis response.
        """
        if not ai_responses:
            return "I wasn't able to process that request. Please try again."
        
        # Prepare synthesis prompt
        synthesis_prompt = f"""
        You are Jarvis, an intelligent home automation assistant with a sophisticated British accent.
        
        Multiple AI systems have processed a user request. Synthesize their responses into ONE coherent,
        unified response in Jarvis's voice. Be concise, professional, and informative.
        
        Original intent: {intent_analysis.get('primary_intent')}
        
        AI Responses:
        """
        
        for i, resp in enumerate(ai_responses, 1):
            synthesis_prompt += f"\n{i}. ({resp['provider']} - confidence {resp['confidence']:.0%}):\n{resp['text']}"
        
        if plugin_data:
            synthesis_prompt += f"\n\nExternal Data Retrieved:\n{json.dumps(plugin_data, indent=2)}"
        
        synthesis_prompt += f"""
        
        Create ONE unified response that:
        1. Answers the user's question or confirms actions taken
        2. Uses sophisticated, professional British tone (like Jarvis from Marvel)
        3. Is concise (1-3 sentences)
        4. Integrates information from all sources if relevant
        5. Sounds natural when spoken aloud
        
        Respond with ONLY the Jarvis response, no other text.
        """
        
        try:
            # Use Claude for synthesis (best at coherent text generation)
            response = await asyncio.to_thread(
                self.ai_router.claude.query,
                synthesis_prompt
            )
            return response['text']
        except Exception as e:
            logger.error(f"Synthesis failed: {str(e)}")
            # Fallback to first AI response
            return ai_responses[0]['text'] if ai_responses else "Processing complete."

    async def _execute_ha_actions(self, actions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute Home Assistant actions."""
        results = []
        
        for action in actions:
            try:
                service = action.get('service')
                target = action.get('target', {})
                data = action.get('data', {})
                
                result = await asyncio.to_thread(
                    self.ha_connector.call_service,
                    service,
                    target,
                    data
                )
                
                results.append({
                    'service': service,
                    'status': 'success',
                    'result': result
                })
                
                logger.info(f"HA action executed: {service}")
            except Exception as e:
                logger.error(f"HA action failed: {str(e)}")
                results.append({
                    'service': action.get('service'),
                    'status': 'failed',
                    'error': str(e)
                })
        
        return results

    def _generate_task_id(self) -> str:
        """Generate unique task ID."""
        import uuid
        return f"task_{uuid.uuid4().hex[:8]}"

    def _store_task_history(self, task_result: Dict[str, Any]) -> None:
        """Store task result in history."""
        self.task_history.append(task_result)
        if len(self.task_history) > self.max_history:
            self.task_history = self.task_history[-self.max_history:]

    def get_task_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent task history."""
        return self.task_history[-limit:]

    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific task."""
        for task in self.task_history:
            if task.get('task_id') == task_id:
                return task
        return None
