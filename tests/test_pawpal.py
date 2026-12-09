from datetime import date, time

from pawpal_system import Owner, Pet, Scheduler, Task


def test_mark_complete_changes_task_status():
	task = Task("Give medication", 5, "high")

	assert task.completed is False

	task.mark_complete()

	assert task.completed is True


def test_completing_daily_task_adds_next_occurrence_to_same_pet():
	pet = Pet("Mochi", "dog")
	task = Task("Feed", 5, "high", frequency="daily", time="07:30")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))

	assert task.completed is True
	assert next_task is not None
	assert next_task.due_date == date(2026, 12, 9)
	assert next_task.completed is False
	assert next_task.time == "07:30"
	assert next_task in pet.tasks


def test_owner_sorts_tasks_chronologically_by_hhmm():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	pet = Pet("Mochi", "dog")
	pet.add_task(Task("Walk", 20, "high", time="09:15"))
	pet.add_task(Task("Breakfast", 10, "medium", time="07:30"))
	pet.add_task(Task("Medication", 5, "high", time="08:05"))
	owner.add_pet(pet)

	sorted_tasks = owner.sort_tasks_by_time()

	assert [task.title for _, task in sorted_tasks] == [
		"Breakfast",
		"Medication",
		"Walk",
	]
	# Sorting returns a new list and does not reorder the pet's stored tasks.
	assert [task.title for task in pet.tasks] == ["Walk", "Breakfast", "Medication"]


def test_owner_filters_tasks_by_completion_and_pet_name():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	mochi = Pet("Mochi", "dog")
	luna = Pet("Luna", "cat")
	mochi.add_task(Task("Walk", 20, "high", completed=True))
	mochi.add_task(Task("Breakfast", 10, "medium"))
	luna.add_task(Task("Medication", 5, "high", completed=True))
	owner.add_pet(mochi)
	owner.add_pet(luna)

	assert [
		(task.title, pet.name)
		for pet, task in owner.filter_tasks(completed=True, pet_name="mochi")
	] == [("Walk", "Mochi")]
	assert [
		(task.title, pet.name)
		for pet, task in owner.filter_tasks(completed=False)
	] == [("Breakfast", "Mochi")]


def test_task_rejects_time_not_in_hhmm_format():
	try:
		Task("Walk", 20, "high", time="9:15")
	except ValueError as error:
		assert str(error) == "Task time must use HH:MM format."
	else:
		raise AssertionError("Invalid task time should be rejected.")


def test_completing_weekly_task_adds_occurrence_seven_days_later():
	pet = Pet("Luna", "cat")
	task = Task("Grooming", 15, "medium", frequency="weekly")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))

	assert next_task is not None
	assert next_task.due_date == date(2026, 12, 15)
	assert next_task in pet.tasks


def test_completing_one_time_task_does_not_create_another_task():
	pet = Pet("Mochi", "dog")
	task = Task("Vet visit", 30, "high")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))

	assert next_task is None
	assert pet.tasks == [task]
	assert task.completed is True


def test_repeated_completion_does_not_create_duplicate_occurrences():
	pet = Pet("Mochi", "dog")
	task = Task("Feed", 5, "high", frequency="daily")
	pet.add_task(task)

	pet.complete_task(task, date(2026, 12, 8))
	second_occurrence = pet.complete_task(task, date(2026, 12, 8))

	assert second_occurrence is None
	assert len(pet.tasks) == 2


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


def test_schedule_skips_completed_and_future_due_tasks():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	pet = Pet("Mochi", "dog")
	completed_task = Task("Already done", 10, "high", completed=True)
	future_task = Task(
		"Tomorrow's feed", 5, "high", frequency="daily", due_date=date(2026, 12, 9)
	)
	due_task = Task(
		"Today's feed", 5, "medium", frequency="daily", due_date=date(2026, 12, 8)
	)
	pet.add_task(completed_task)
	pet.add_task(future_task)
	pet.add_task(due_task)
	owner.add_pet(pet)

	schedule = Scheduler().generate_schedule(owner, date(2026, 12, 8))

	assert [entry.task for entry in schedule.entries] == [due_task]
