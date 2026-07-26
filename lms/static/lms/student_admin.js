document.addEventListener('DOMContentLoaded', function () {
    const courseField = document.getElementById('id_course');
    const batchField = document.getElementById('id_batch');

    if (!courseField || !batchField) return;

    function updateBatches() {
        const courseId = courseField.value;
        batchField.innerHTML = '<option value="">---------</option>';

        if (!courseId) return;

        fetch(`/api/batches-by-course/?course_id=${courseId}`)
            .then(response => response.json())
            .then(data => {
                data.forEach(batch => {
                    const option = document.createElement('option');
                    option.value = batch.id;
                    option.textContent = batch.name;
                    batchField.appendChild(option);
                });
            });
    }

    courseField.addEventListener('change', updateBatches);
    updateBatches();
});