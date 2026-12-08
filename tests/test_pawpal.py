from datetime import date, time

from pawpal_system import Owner, Pet, Scheduler, Task


def test_mark_complete_changes_task_status():
	task = Task("Give medication", 5, "high")

	assert task.completed is False

	task.mark_complete()

	assert task.completed is True


def test_adding_task_increases_pet_task_count():
	pet = Pet("Mochi", "dog")
	task = Task("Morning walk", 20, "high")

	initial_count = pet.task_count
	assert initial_count == 0

	pet.add_task(task)

	assert pet.task_count == initial_count + 1


def test_schedule_combines_pets_within_owner_availability():
	owner = Owner("Jordan", time(8, 0), time(8, 35))
	mochi = Pet("Mochi", "dog")
	luna = Pet("Luna", "cat")
	mochi.add_task(Task("Morning walk", 20, "high"))
	luna.add_task(Task("Medication", 15, "medium"))
	owner.add_pet(mochi)
	owner.add_pet(luna)

	schedule = Scheduler().generate_schedule(owner, date(2026, 12, 8))

	assert [(entry.pet.name, entry.task.title) for entry in schedule.entries] == [
		("Mochi", "Morning walk"),
		("Luna", "Medication"),
	]
	assert [entry.start_time for entry in schedule.entries] == [
		time(8, 0),
		time(8, 20),
	]
	assert schedule.total_minutes() == 35
