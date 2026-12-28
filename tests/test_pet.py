"""Tests for the Axolotl companion logic and pixel-art frame builder."""

import pytest

from core.pet import BASE_BODY, Activity, Axolotl, Mood, build_frame


def test_starts_idle_with_default_stats(data_dir):
    """A new axolotl starts idle with valid default hunger and happiness."""
    pet = Axolotl()
    assert pet.activity is Activity.IDLE
    assert pet.mood is Mood.IDLE
    assert 0 <= pet.hunger <= 100
    assert 0 <= pet.happiness <= 100
    assert pet.fullness == 100 - pet.hunger


def test_eating_and_stress_temporarily_override_activity(data_dir):
    """Mood shows eating or stress without losing the underlying activity."""
    pet = Axolotl()
    pet.start_studying()
    assert pet.activity is Activity.STUDYING
    assert pet.mood is Mood.STUDYING

    # High CPU stress covers studying, then eating covers stress.
    pet.set_stressed(True)
    assert pet.mood is Mood.STRESSED
    assert pet.activity is Activity.STUDYING

    pet.feed(duration=4.0)
    assert pet.mood is Mood.EATING

    # After 4 seconds of eating, stress is visible again; once CPU calms down, studying returns.
    pet.tick(2.0)
    assert pet.mood is Mood.EATING
    pet.tick(2.0)
    assert pet.mood is Mood.STRESSED

    pet.set_stressed(False)
    assert pet.mood is Mood.STUDYING


def test_feed_updates_stats_and_clamps_bounds(data_dir):
    """Feeding lowers hunger, increases happiness, and keeps values within 0..100."""
    pet = Axolotl()
    pet.hunger = 10
    pet.happiness = 95
    pet.feed()
    assert pet.hunger == 0
    assert pet.happiness == 100
    assert pet.tasks_fed == 1


def test_rest_and_go_idle_update_activity(data_dir):
    """Switching between studying, resting, and idle updates the mood."""
    pet = Axolotl()
    pet.start_studying()
    assert pet.mood is Mood.STUDYING
    pet.rest()
    assert pet.activity is Activity.SLEEPING
    assert pet.mood is Mood.SLEEPING
    pet.go_idle()
    assert pet.activity is Activity.IDLE
    assert pet.mood is Mood.IDLE


def test_pet_interaction_triggers_happy_mood_and_boosts_happiness(data_dir):
    """Petting enters Mood.HAPPY temporarily, boosts happiness, and restores activity."""
    pet = Axolotl()
    pet.start_studying()
    pet.happiness = 50
    before = pet.speech
    after = pet.pet(duration=3.5)

    assert pet.mood is Mood.HAPPY
    assert pet.happiness == 55
    assert after != before

    pet.tick(3.5)
    assert pet.mood is Mood.STUDYING


def test_tick_rotates_coding_reminders(data_dir):
    """After REMINDER_INTERVAL seconds, the speech bubble moves to the next reminder."""
    pet = Axolotl()
    before = pet.speech
    pet.tick(pet.REMINDER_INTERVAL)
    assert pet.speech != before


def test_stats_gradually_decay_over_time(data_dir):
    """Food (fullness) and happiness drain slowly over long sessions and clamp at 0."""
    pet = Axolotl()
    start_food = pet.fullness
    start_happy = pet.happiness

    pet.tick(pet.HUNGER_DECAY_INTERVAL)
    assert pet.fullness == start_food - 5

    pet.tick(pet.HAPPINESS_DECAY_INTERVAL)
    assert pet.happiness == start_happy - 5

    # Huge elapsed time clamps cleanly at 0..100 without going negative.
    pet.tick(pet.HAPPINESS_DECAY_INTERVAL * 50)
    assert pet.fullness == 0
    assert pet.happiness == 0


def test_state_persists_across_restarts(data_dir):
    """Saved companion stats are restored when creating a new Axolotl instance."""
    pet = Axolotl(name="Pinky")
    pet.hunger = 45
    pet.happiness = 70
    pet.feed()

    reloaded = Axolotl()
    assert reloaded.name == "Pinky"
    assert reloaded.hunger == 20
    assert reloaded.happiness == 85
    assert reloaded.tasks_fed == 1


def test_rename_updates_and_validates_name(data_dir):
    """Renaming saves the new name and rejects blank or overly long names."""
    pet = Axolotl()
    pet.rename("  Mochi  ")
    assert Axolotl().name == "Mochi"

    with pytest.raises(ValueError):
        pet.rename("   ")
    with pytest.raises(ValueError):
        pet.rename("A" * 21)
    assert pet.name == "Mochi"


@pytest.mark.parametrize("mood", list(Mood))
def test_every_mood_builds_two_distinct_animation_frames(mood):
    """Each mood produces a valid 44x32 pixel grid that animates between steps."""
    grid0, ov0 = build_frame(mood, step=0)
    grid1, ov1 = build_frame(mood, step=1)

    expected_rows = len(BASE_BODY)
    expected_cols = len(BASE_BODY[0])

    assert len(grid0) == expected_rows
    assert all(len(row) == expected_cols for row in grid0)
    assert len(grid1) == expected_rows
    assert all(len(row) == expected_cols for row in grid1)
    assert (grid0, ov0) != (grid1, ov1)
