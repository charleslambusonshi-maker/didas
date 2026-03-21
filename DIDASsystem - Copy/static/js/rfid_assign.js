// RFID Live Scanner for Assign Mode
let rfidAssignMode = false;
let currentStudentId = null;

function enableRFIDAssign(id) {
    rfidAssignMode = true;
    currentStudentId = id;
    document.querySelector('.modal-content h3').innerHTML = 'Scan RFID Card Now <span id="scanStatus">Ready...</span>';
    document.getElementById('rfidInput').style.display = 'none';
    
    // Listen for server broadcasts or poll
    pollForScan();
}

function pollForScan() {
    if (!rfidAssignMode) return;
    
    fetch('/api/last_scan')
        .then(res => res.json())
        .then(data => {
            if (data.uid && data.status === 'unknown') { // New unknown UID = perfect for assign
                document.getElementById('rfidInput').value = data.uid;
                document.querySelector('#scanStatus').textContent = `Scanned: ${data.uid} ✓`;
                document.querySelector('.modal-content h3').innerHTML = `Assign <strong>${data.uid}</strong> to Student?`;
                rfidAssignMode = false;
                return;
            }
        })
        .catch(err => console.log('Scan poll:', err))
        .finally(() => {
            if (rfidAssignMode) setTimeout(pollForScan, 1000);
        });
}

function disableRFIDAssign() {
    rfidAssignMode = false;
    currentStudentId = null;
}

