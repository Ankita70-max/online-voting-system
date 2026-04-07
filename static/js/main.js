// VoteSecure — Main JS

// Auto-dismiss flash messages after 4s
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.flash').forEach(flash => {
    setTimeout(() => flash.remove(), 4000);
  });

  // Animate result bars
  document.querySelectorAll('.result-bar').forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0%';
    setTimeout(() => { bar.style.width = target; }, 200);
  });
});

// Vote confirmation
function confirmVote(name) {
  return confirm(`Confirm your vote for "${name}"?\n\nThis action cannot be undone.`);
}
