from pawpal_system import Pet, Task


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
