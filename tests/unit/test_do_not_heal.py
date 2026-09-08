"""Unit tests for DO_NOT_HEAL state emission."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone

from app.pipeline.orchestrator import process_observation
from app.pipeline.hypothesis.hypothesis_engine import HypothesisDecision
from app.pipeline.healing.healing_orchestrator import HealingResult
from app.pipeline.results import (
    PhysicsEvidence,
    TemporalEvidence,
    SpatialEvidence,
    BehaviourEvidence,
    PipelineResult,
)


@pytest.fixture
def mock_db():
    """Create a mock database session."""
    db = AsyncMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.flush = AsyncMock()
    db.add = MagicMock()
    return db


@pytest.fixture
def sample_obs():
    """Create a sample observation."""
    return {
        "station_id": "TEST-001",
        "timestamp": datetime.now(timezone.utc),
        "temperature_c": 35.0,  # Spike
        "pressure_hpa": 1013.25,
        "humidity_rh": 60.0,
        "edge_state": "NORMAL",
        "obs_id": 1,
    }


class TestDoNotHealState:
    """Tests for DO_NOT_HEAL state emission."""

    @pytest.mark.asyncio
    @patch("app.pipeline.orchestrator.evaluate_hypothesis")
    @patch("app.pipeline.orchestrator.execute_self_healing_cascade")
    @patch("app.pipeline.orchestrator.physics_qc")
    @patch("app.pipeline.orchestrator.temporal_qc")
    @patch("app.pipeline.orchestrator.spatial_qc")
    @patch("app.pipeline.orchestrator.behaviour_qc")
    @patch("app.pipeline.orchestrator.evaluate_edge_gate")
    @patch("app.pipeline.orchestrator.write_qc_event")
    @patch("app.pipeline.orchestrator.write_trusted_observation")
    @patch("app.pipeline.orchestrator.upsert_sensor_health")
    async def test_do_not_heal_emitted_when_healing_declined(
        self,
        mock_upsert_health,
        mock_write_trusted,
        mock_write_event,
        mock_edge_gate,
        mock_behaviour_qc,
        mock_spatial_qc,
        mock_temporal_qc,
        mock_physics_qc,
        mock_execute_healing,
        mock_evaluate_hypothesis,
        sample_obs,
        mock_db,
    ):
        """Test that DO_NOT_HEAL is emitted when confidence gate declines healing."""
        # Setup mocks
        mock_edge_gate.return_value = "NORMAL"
        mock_physics_qc.return_value = PhysicsEvidence(is_valid=True, violations=[], physics_score=0.8)
        mock_temporal_qc.return_value = TemporalEvidence(z_score=3.5, persistence_score=0.7, cusum_sp=6.0)
        mock_spatial_qc.return_value = SpatialEvidence(spatial_score=0.4, neighbour_count=3)
        mock_behaviour_qc.return_value = BehaviourEvidence(noise_score=0.2, behaviour_score=0.8)

        # Hypothesis decides to diagnose (fault detected)
        mock_evaluate_hypothesis.return_value = HypothesisDecision(
            decision="DIAGNOSE",
            state="FAULT",
            confidence=0.85,
            weather_score=0.2,
            fault_score=0.8,
            primary_root_cause="spike",
        )

        # Healing cascade declines (confidence gate rejects)
        mock_execute_healing.return_value = HealingResult(
            reconstructed_obs=sample_obs,
            tier_used="NONE",
            healing_confidence=0.0,
            is_healed=False,
        )

        # Mock DB queries
        mock_db.execute.return_value = MagicMock(scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=None))))

        # Mock QC event write
        mock_qc_event = MagicMock()
        mock_qc_event.id = 1
        mock_write_event.return_value = mock_qc_event

        # Run pipeline
        result = await process_observation(sample_obs, mock_db)

        # Verify DO_NOT_HEAL state is emitted
        assert result.state == "DO_NOT_HEAL"
        assert result.root_cause == "spike"

        # Verify the state was persisted
        mock_write_event.assert_called_once()
        write_call_args = mock_write_event.call_args[0]
        assert write_call_args[1].state == "DO_NOT_HEAL"

    @pytest.mark.asyncio
    @patch("app.pipeline.orchestrator.evaluate_hypothesis")
    @patch("app.pipeline.orchestrator.execute_self_healing_cascade")
    @patch("app.pipeline.orchestrator.physics_qc")
    @patch("app.pipeline.orchestrator.temporal_qc")
    @patch("app.pipeline.orchestrator.spatial_qc")
    @patch("app.pipeline.orchestrator.behaviour_qc")
    @patch("app.pipeline.orchestrator.evaluate_edge_gate")
    @patch("app.pipeline.orchestrator.write_qc_event")
    @patch("app.pipeline.orchestrator.write_trusted_observation")
    @patch("app.pipeline.orchestrator.upsert_sensor_health")
    async def test_reconstructed_when_healing_succeeds(
        self,
        mock_upsert_health,
        mock_write_trusted,
        mock_write_event,
        mock_edge_gate,
        mock_behaviour_qc,
        mock_spatial_qc,
        mock_temporal_qc,
        mock_physics_qc,
        mock_execute_healing,
        mock_evaluate_hypothesis,
        sample_obs,
        mock_db,
    ):
        """Test that RECONSTRUCTED is emitted when healing succeeds."""
        # Setup mocks
        mock_edge_gate.return_value = "NORMAL"
        mock_physics_qc.return_value = PhysicsEvidence(is_valid=True, violations=[], physics_score=0.8)
        mock_temporal_qc.return_value = TemporalEvidence(z_score=3.5, persistence_score=0.7, cusum_sp=6.0)
        mock_spatial_qc.return_value = SpatialEvidence(spatial_score=0.4, neighbour_count=3)
        mock_behaviour_qc.return_value = BehaviourEvidence(noise_score=0.2, behaviour_score=0.8)

        # Hypothesis decides to diagnose
        mock_evaluate_hypothesis.return_value = HypothesisDecision(
            decision="DIAGNOSE",
            state="FAULT",
            confidence=0.85,
            weather_score=0.2,
            fault_score=0.8,
            primary_root_cause="spike",
        )

        # Healing cascade succeeds
        healed_obs = dict(sample_obs)
        healed_obs["temperature_c"] = 25.0
        mock_execute_healing.return_value = HealingResult(
            reconstructed_obs=healed_obs,
            tier_used="TIER_1_KRIGING",
            healing_confidence=0.9,
            is_healed=True,
        )

        # Mock DB queries
        mock_db.execute.return_value = MagicMock(scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=None))))

        # Mock QC event write
        mock_qc_event = MagicMock()
        mock_qc_event.id = 1
        mock_write_event.return_value = mock_qc_event

        # Run pipeline
        result = await process_observation(sample_obs, mock_db)

        # Verify RECONSTRUCTED state is emitted
        assert result.state == "RECONSTRUCTED"

    @pytest.mark.asyncio
    @patch("app.pipeline.orchestrator.evaluate_hypothesis")
    @patch("app.pipeline.orchestrator.physics_qc")
    @patch("app.pipeline.orchestrator.temporal_qc")
    @patch("app.pipeline.orchestrator.spatial_qc")
    @patch("app.pipeline.orchestrator.behaviour_qc")
    @patch("app.pipeline.orchestrator.evaluate_edge_gate")
    @patch("app.pipeline.orchestrator.write_qc_event")
    @patch("app.pipeline.orchestrator.write_trusted_observation")
    @patch("app.pipeline.orchestrator.upsert_sensor_health")
    async def test_preserved_when_extreme_weather(
        self,
        mock_upsert_health,
        mock_write_trusted,
        mock_write_event,
        mock_edge_gate,
        mock_behaviour_qc,
        mock_spatial_qc,
        mock_temporal_qc,
        mock_physics_qc,
        mock_evaluate_hypothesis,
        sample_obs,
        mock_db,
    ):
        """Test that VALID is emitted when extreme weather is preserved."""
        # Setup mocks
        mock_edge_gate.return_value = "NORMAL"
        mock_physics_qc.return_value = PhysicsEvidence(is_valid=True, violations=[], physics_score=0.95)
        mock_temporal_qc.return_value = TemporalEvidence(z_score=1.5, persistence_score=0.2, cusum_sp=0.5)
        mock_spatial_qc.return_value = SpatialEvidence(spatial_score=0.9, neighbour_count=5)
        mock_behaviour_qc.return_value = BehaviourEvidence(noise_score=0.1, behaviour_score=0.9)

        # Hypothesis decides to preserve (extreme weather)
        mock_evaluate_hypothesis.return_value = HypothesisDecision(
            decision="PRESERVE",
            state="VALID",
            confidence=0.95,
            weather_score=0.9,
            fault_score=0.1,
            primary_root_cause="NONE",
        )

        # Mock DB queries
        mock_db.execute.return_value = MagicMock(scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=None))))

        # Mock QC event write
        mock_qc_event = MagicMock()
        mock_qc_event.id = 1
        mock_write_event.return_value = mock_qc_event

        # Run pipeline
        result = await process_observation(sample_obs, mock_db)

        # Verify VALID state is emitted
        assert result.state == "VALID"
