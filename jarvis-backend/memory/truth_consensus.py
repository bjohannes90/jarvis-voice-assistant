"""Truth consensus module for determining ground truth across multiple sources."""

import logging
from typing import Dict, List, Any, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class TruthResolution(Enum):
    """Truth resolution strategy."""
    CONSENSUS = "consensus"  # Majority agreement
    TIMESTAMP = "timestamp"  # Most recent
    PRIORITY = "priority"    # By source priority
    VERIFICATION = "verification"  # By verification status


class TruthConsensus:
    """Determines ground truth using multiple verification methods."""

    def __init__(self, resolution_strategy: TruthResolution = TruthResolution.CONSENSUS):
        """Initialize truth consensus engine."""
        self.strategy = resolution_strategy
        self.source_priority = {
            'local': 3,
            'google_drive': 2,
            'cloud': 2
        }
        self.verification_methods = []

    def determine_truth(self, 
                       claims: Dict[str, Dict[str, Any]],
                       metadata: Dict[str, Any] = None) -> Tuple[Any, Dict[str, Any]]:
        """Determine ground truth from multiple claims.
        
        Args:
            claims: Dict of {source: {data, verification_status, timestamp}}
            metadata: Additional context
        
        Returns:
            Tuple of (truth_value, resolution_report)
        """
        resolution_report = {
            'total_claims': len(claims),
            'strategy_used': self.strategy.value,
            'sources_consulted': list(claims.keys()),
            'verification_results': {},
            'resolution_confidence': 0.0
        }
        
        if not claims:
            return None, {'error': 'No claims to resolve'}
        
        # Apply resolution strategy
        if self.strategy == TruthResolution.CONSENSUS:
            truth, confidence = self._resolve_by_consensus(claims)
        elif self.strategy == TruthResolution.TIMESTAMP:
            truth, confidence = self._resolve_by_timestamp(claims)
        elif self.strategy == TruthResolution.PRIORITY:
            truth, confidence = self._resolve_by_priority(claims)
        else:
            truth, confidence = self._resolve_by_verification(claims)
        
        resolution_report['resolution_confidence'] = confidence
        resolution_report['selected_truth'] = truth
        
        return truth, resolution_report

    def _resolve_by_consensus(self, claims: Dict[str, Dict[str, Any]]) -> Tuple[Any, float]:
        """Resolve by consensus (majority agreement)."""
        # Count matching values
        value_counts = {}
        for source, claim in claims.items():
            value = claim.get('value')
            value_str = str(value)
            if value_str not in value_counts:
                value_counts[value_str] = {'sources': [], 'original': value}
            value_counts[value_str]['sources'].append(source)
        
        # Find majority
        if not value_counts:
            return None, 0.0
        
        majority = max(value_counts.values(), key=lambda x: len(x['sources']))
        confidence = len(majority['sources']) / len(claims)
        
        logger.info(f"Consensus resolved with confidence {confidence:.0%}")
        return majority['original'], confidence

    def _resolve_by_timestamp(self, claims: Dict[str, Dict[str, Any]]) -> Tuple[Any, float]:
        """Resolve by most recent timestamp."""
        most_recent = None
        most_recent_source = None
        
        for source, claim in claims.items():
            timestamp = claim.get('timestamp')
            if timestamp:
                if most_recent is None or timestamp > most_recent:
                    most_recent = timestamp
                    most_recent_source = source
        
        if most_recent_source:
            logger.info(f"Resolved by timestamp from {most_recent_source}")
            return claims[most_recent_source].get('value'), 0.8
        
        return None, 0.0

    def _resolve_by_priority(self, claims: Dict[str, Dict[str, Any]]) -> Tuple[Any, float]:
        """Resolve by source priority."""
        best_source = None
        best_priority = -1
        
        for source in claims.keys():
            priority = self.source_priority.get(source, 0)
            if priority > best_priority:
                best_priority = priority
                best_source = source
        
        if best_source:
            logger.info(f"Resolved by priority: {best_source}")
            return claims[best_source].get('value'), 0.85
        
        return None, 0.0

    def _resolve_by_verification(self, claims: Dict[str, Dict[str, Any]]) -> Tuple[Any, float]:
        """Resolve by verification status."""
        verified_claims = {}
        for source, claim in claims.items():
            if claim.get('verified', False):
                verified_claims[source] = claim
        
        if verified_claims:
            # Use consensus among verified claims
            return self._resolve_by_consensus(verified_claims)
        
        # Fall back to consensus of all claims
        return self._resolve_by_consensus(claims)

    def set_source_priority(self, source_priorities: Dict[str, int]) -> None:
        """Set priority for sources (higher = more trusted)."""
        self.source_priority.update(source_priorities)
        logger.info(f"Updated source priorities: {self.source_priority}")
