$(function () {
  const csrfToken = $('meta[name="csrf-token"]').attr('content');
  $.ajaxSetup({
    beforeSend(xhr) { xhr.setRequestHeader('X-CSRF-Token', csrfToken); }
  });

  function showAlert(message, type) {
    $('#alert-area').empty().append($('<div>').addClass('alert alert-' + type).text(message));
  }

  function setBusy($button, busy) {
    if (busy) {
      $button.data('original', $button.html()).prop('disabled', true).find('.button-label').text('Please wait...');
    } else {
      $button.prop('disabled', false);
      if ($button.data('original')) $button.html($button.data('original'));
    }
  }

  function renderSummary(items) {
    const counts = {Pending: 0, Approved: 0, Rejected: 0};
    items.forEach(function (item) { if (counts[item.status] !== undefined) counts[item.status]++; });
    $('#summary-row').empty();
    Object.keys(counts).forEach(function (status) {
      const box = $('<div>').addClass('col-4').append(
        $('<div>').addClass('summary-box').append($('<span>').text(status), $('<strong>').text(counts[status]))
      );
      $('#summary-row').append(box);
    });
  }

  function renderRows(items) {
    const role = $('#user-role').val();
    const body = $('#leave-table-body').empty();
    $('#empty-state').toggle(items.length === 0);
    items.forEach(function (item) {
      const row = $('<tr>');
      row.append($('<td>').text(item.employee_name || '-'));
      row.append($('<td>').text(item.leave_type));
      row.append($('<td>').text(item.start_date + ' to ' + item.end_date));
      row.append($('<td>').text(item.reason));
      row.append($('<td>').append($('<span>').addClass('badge status-badge').addClass(item.status === 'Approved' ? 'bg-success' : item.status === 'Rejected' ? 'bg-danger' : 'bg-warning text-dark').text(item.status)));
      row.append($('<td>').text(item.admin_comment || '-'));

      const actions = $('<td>');
      if (role === 'Admin' && item.status === 'Pending') {
        const comment = $('<input>').addClass('form-control form-control-sm mb-1').attr('placeholder', 'Optional comment');
        const approve = $('<button>').addClass('btn btn-success btn-sm me-1').text('Approve').data('status', 'Approved');
        const reject = $('<button>').addClass('btn btn-danger btn-sm').text('Reject').data('status', 'Rejected');
        actions.append(comment, approve, reject);
        approve.add(reject).on('click', function () {
          const button = $(this);
          button.prop('disabled', true);
          $.ajax({type: 'PATCH', url: '/api/leaves/' + item.id + '/decision', contentType: 'application/json', data: JSON.stringify({status: button.data('status'), admin_comment: comment.val()})})
            .done(function () { showAlert('Decision saved.', 'success'); loadLeaves(); })
            .fail(function (xhr) { showAlert(xhr.responseJSON && xhr.responseJSON.error ? xhr.responseJSON.error : 'Decision failed.', 'danger'); })
            .always(function () { button.prop('disabled', false); });
        });
      } else if (role === 'Employee' && item.status === 'Pending') {
        const edit = $('<button>').addClass('btn btn-outline-primary btn-sm me-1').text('Edit');
        const cancel = $('<button>').addClass('btn btn-outline-danger btn-sm').text('Cancel');

        edit.on('click', function () {
          const leaveType = window.prompt('Leave type (Casual, Sick, Annual, Unpaid):', item.leave_type);
          if (leaveType === null) return;
          const startDate = window.prompt('Start date (YYYY-MM-DD):', item.start_date);
          if (startDate === null) return;
          const endDate = window.prompt('End date (YYYY-MM-DD):', item.end_date);
          if (endDate === null) return;
          const reason = window.prompt('Reason:', item.reason);
          if (reason === null) return;

          edit.prop('disabled', true);
          $.ajax({
            type: 'PUT',
            url: '/api/leaves/' + item.id,
            contentType: 'application/json',
            data: JSON.stringify({leave_type: leaveType, start_date: startDate, end_date: endDate, reason: reason})
          })
            .done(function () { showAlert('Request updated.', 'success'); loadLeaves(); })
            .fail(function (xhr) { showAlert(xhr.responseJSON && xhr.responseJSON.error ? xhr.responseJSON.error : 'Update failed.', 'danger'); })
            .always(function () { edit.prop('disabled', false); });
        });

        cancel.on('click', function () {
          if (!window.confirm('Cancel this leave request?')) return;
          cancel.prop('disabled', true);
          $.ajax({type: 'DELETE', url: '/api/leaves/' + item.id})
            .done(function () { showAlert('Request cancelled.', 'success'); loadLeaves(); })
            .fail(function (xhr) { showAlert(xhr.responseJSON && xhr.responseJSON.error ? xhr.responseJSON.error : 'Cancellation failed.', 'danger'); })
            .always(function () { cancel.prop('disabled', false); });
        });
        actions.append(edit, cancel);
      }
      row.append(actions);
      body.append(row);
    });
  }

  function loadLeaves() {
    $('#loading-indicator').removeClass('d-none');
    const params = {};
    if ($('#status-filter').length) params.status = $('#status-filter').val();
    $.get('/api/leaves', params)
      .done(function (data) { renderSummary(data.items); renderRows(data.items); })
      .fail(function (xhr) {
        if (xhr.status === 401) window.location.href = '/login';
        showAlert(xhr.responseJSON && xhr.responseJSON.error ? xhr.responseJSON.error : 'Could not load requests.', 'danger');
      })
      .always(function () { $('#loading-indicator').addClass('d-none'); });
  }

  $('#login-form').on('submit', function (event) {
    event.preventDefault();
    const button = $(this).find('button[type="submit"]');
    setBusy(button, true);
    $.ajax({type: 'POST', url: '/login', contentType: 'application/json', data: JSON.stringify({email: $('#email').val(), password: $('#password').val(), csrf_token: $('#csrf-token').val()})})
      .done(function () { window.location.href = '/dashboard'; })
      .fail(function (xhr) { showAlert(xhr.responseJSON && xhr.responseJSON.error ? xhr.responseJSON.error : 'Login failed.', 'danger'); })
      .always(function () { setBusy(button, false); });
  });

  $('#leave-form').on('submit', function (event) {
    event.preventDefault();
    const button = $(this).find('button[type="submit"]');
    setBusy(button, true);
    $.ajax({type: 'POST', url: '/api/leaves', contentType: 'application/json', data: JSON.stringify({leave_type: $('#leave-type').val(), start_date: $('#start-date').val(), end_date: $('#end-date').val(), reason: $('#reason').val()})})
      .done(function () { showAlert('Leave request submitted.', 'success'); $('#leave-form')[0].reset(); loadLeaves(); })
      .fail(function (xhr) { showAlert(xhr.responseJSON && xhr.responseJSON.error ? xhr.responseJSON.error : 'Submission failed.', 'danger'); })
      .always(function () { setBusy(button, false); });
  });

  $('#logout-button').on('click', function () {
    $.ajax({type: 'POST', url: '/logout'}).always(function () { window.location.href = '/login'; });
  });
  $('#refresh-button').on('click', loadLeaves);
  $('#status-filter').on('change', loadLeaves);

  if ($('#leave-table-body').length) loadLeaves();
});
