import re

from django import forms
from django.forms import inlineformset_factory
from django.db.models import F
from django.utils.translation import gettext_lazy as _
from .models import Match, Division, Tournament, TournamentDay
from players.models import Player, Team


# ── Score validation helpers ──────────────────────────────────────────────────

def _parse_score(score_str):
    """Parse '21-15, 18-21, 21-18' → list of (a, b) int tuples.

    Raises ValueError with a Danish message on bad format.
    """
    sets = []
    for part in score_str.split(','):
        part = part.strip()
        m = re.match(r'^(\d+)-(\d+)$', part)
        if not m:
            raise ValueError(
                _("Invalid format: '%(part)s'. Write each set as e.g. 21-15") % {'part': part}
            )
        sets.append((int(m.group(1)), int(m.group(2))))
    if not sets:
        raise ValueError(_("No set score found"))
    return sets


def _validate_set(a, b, points_to_win=21, max_points=30):
    """Return an error string if (a, b) breaks the configured set-score rules."""
    if a == b:
        return _("%(a)s-%(b)s: a set cannot end in a draw") % {'a': a, 'b': b}
    w, l = (a, b) if a > b else (b, a)
    if w < points_to_win:
        return _("%(a)s-%(b)s: the winner must have at least %(points)s points") % {
            'a': a, 'b': b, 'points': points_to_win,
        }
    if w > max_points:
        return _("%(a)s-%(b)s: maximum score is %(max)s-%(other)s") % {
            'a': a, 'b': b, 'max': max_points, 'other': max_points - 1,
        }
    if w == points_to_win and l <= points_to_win - 2:
        return ""   # normal win
    if w > points_to_win and w - l == 2:
        return ""   # deuce win (22-20 … 30-28)
    if w == max_points and l == max_points - 1:
        return ""   # max deuce (already covered above, explicit for clarity)
    if w == points_to_win and l == points_to_win - 1:
        return _("%(a)s-%(b)s: at %(deuce)s-%(deuce)s play continues to 2 points difference (e.g. %(example_winner)s-%(example_loser)s)") % {
            'a': a, 'b': b, 'deuce': points_to_win - 1,
            'example_winner': points_to_win + 2, 'example_loser': points_to_win,
        }
    return _("%(a)s-%(b)s: invalid set result (in extended play the difference must be exactly 2 points)") % {'a': a, 'b': b}


class TournamentForm(forms.ModelForm):
    """Form used to create and edit tournaments."""

    # Hard limit on uploaded logo size (bytes). nginx already caps the request
    # body at 20 MB; this is a stricter app-level limit specifically for logos.
    MAX_LOGO_BYTES = 2 * 1024 * 1024  # 2 MB
    ALLOWED_LOGO_FORMATS = {'PNG', 'JPEG', 'GIF', 'WEBP'}

    class Meta:
        model = Tournament
        fields = [
            'name', 'date', 'division_model',
            'scoring_model',
            'single_match_duration', 'double_match_duration', 'player_break_time',
            'allow_self_report', 'require_player_arrival',
            'logo',
        ]
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def clean_logo(self):
        """Validate that the uploaded logo is a real raster image of allowed type.

        Rejects SVG and other non-raster formats (SVG can contain
        ``<script>`` tags and would be served from the same origin under
        ``/media/`` — a stored-XSS risk). Also enforces a 2 MB size cap.
        """
        logo = self.cleaned_data.get('logo')
        if not logo:
            return logo

        # ``logo`` may be the existing FieldFile when the form is bound but
        # no new file was uploaded — in that case there is nothing to validate.
        if not hasattr(logo, 'file') or not getattr(logo, 'name', None):
            return logo
        # An existing stored image has no ``size`` change to validate again.
        is_new_upload = hasattr(logo, 'content_type') or getattr(logo, '_committed', True) is False
        if not is_new_upload:
            return logo

        if logo.size > self.MAX_LOGO_BYTES:
            raise forms.ValidationError(
                _("The logo file is too large (max %(mb)d MB).")
                % {'mb': self.MAX_LOGO_BYTES // (1024 * 1024)}
            )

        # Verify the file really is a supported raster image by parsing it
        # with Pillow. ``verify()`` reads the header without decoding pixels.
        try:
            from PIL import Image, UnidentifiedImageError
            logo.seek(0)
            with Image.open(logo) as img:
                img.verify()
                fmt = (img.format or '').upper()
        except (UnidentifiedImageError, Exception) as exc:  # noqa: BLE001
            raise forms.ValidationError(
                _("The logo could not be read as a valid image.")
            ) from exc
        finally:
            try:
                logo.seek(0)
            except Exception:
                pass

        if fmt not in self.ALLOWED_LOGO_FORMATS:
            raise forms.ValidationError(
                _("Unsupported image format '%(fmt)s'. Allowed: PNG, JPEG, GIF, WEBP.")
                % {'fmt': fmt or '?'}
            )
        return logo


class DivisionForm(forms.ModelForm):
    """Form used to create and edit divisions."""

    class Meta:
        model = Division
        fields = ['name', 'discipline', 'tournament_type', 'group_count', 'advance_count', 'schedule_priority', 'gold_count', 'silver_count', 'bronze_count']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': _('e.g. Mens singles A, Womens doubles B …')}),
            'group_count': forms.NumberInput(attrs={'min': 1, 'max': 16}),
            'advance_count': forms.NumberInput(attrs={'min': 1, 'max': 8}),
            'schedule_priority': forms.NumberInput(attrs={'min': 1, 'max': 10, 'style': 'width:4rem;'}),
            'gold_count': forms.NumberInput(attrs={'min': 0, 'max': 4, 'style': 'width:4rem;'}),
            'silver_count': forms.NumberInput(attrs={'min': 0, 'max': 4, 'style': 'width:4rem;'}),
            'bronze_count': forms.NumberInput(attrs={'min': 0, 'max': 4, 'style': 'width:4rem;'}),
        }

    def __init__(self, *args, **kwargs):
        """Set optional defaults for bracket and medal fields.

        Args:
            *args: Positional arguments passed to ``ModelForm``.
            **kwargs: Keyword arguments passed to ``ModelForm``.
        """
        super().__init__(*args, **kwargs)
        self.fields['group_count'].required = False
        self.fields['advance_count'].required = False
        self.fields['group_count'].initial = 2
        self.fields['advance_count'].initial = 2
        self.fields['schedule_priority'].required = False
        self.fields['schedule_priority'].initial = 5
        self.fields['gold_count'].required = False
        self.fields['gold_count'].initial = 1
        self.fields['silver_count'].required = False
        self.fields['silver_count'].initial = 1
        self.fields['bronze_count'].required = False
        self.fields['bronze_count'].initial = 0

    def clean_group_count(self):
        """Return a default group count when omitted.

        Returns:
            int: Provided group count or the default value ``2``.
        """
        val = self.cleaned_data.get('group_count')
        val = val if val is not None else 2
        if val < 1:
            raise forms.ValidationError(_("The number of groups must be at least one."))
        return val

    def clean_advance_count(self):
        """Return a default advance count when omitted.

        Returns:
            int: Provided advance count or the default value ``2``.
        """
        val = self.cleaned_data.get('advance_count')
        return val if val is not None else 2

    def clean_schedule_priority(self):
        """Clamp schedule priority to the supported range.

        Returns:
            int: Priority constrained to the inclusive range 1..10.
        """
        val = self.cleaned_data.get('schedule_priority')
        if val is None:
            return 5
        return max(1, min(10, int(val)))

    def clean_gold_count(self):
        """Return default gold medal count when omitted.

        Returns:
            int: Provided gold count or the default value ``1``.
        """
        val = self.cleaned_data.get('gold_count')
        return val if val is not None else 1

    def clean_silver_count(self):
        """Return default silver medal count when omitted.

        Returns:
            int: Provided silver count or the default value ``1``.
        """
        val = self.cleaned_data.get('silver_count')
        return val if val is not None else 1

    def clean_bronze_count(self):
        """Return default bronze medal count when omitted.

        Returns:
            int: Provided bronze count or the default value ``0``.
        """
        val = self.cleaned_data.get('bronze_count')
        return val if val is not None else 0


class DivisionPlayersForm(forms.Form):
    """For single-discipline divisions – select individual players."""
    players = forms.ModelMultipleChoiceField(
        queryset=Player.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label=_("Players"),
    )

    def __init__(self, *args, division=None, owner=None, **kwargs):
        """Configure player choices and initial selections.

        Args:
            *args: Positional arguments passed to ``Form``.
            division: Division whose current participants should be pre-selected.
            owner: User used to scope player choices.
            **kwargs: Keyword arguments passed to ``Form``.
        """
        super().__init__(*args, **kwargs)
        qs = Player.objects.order_by('name')
        if owner is not None:
            qs = qs.filter(owner=owner)
        self.fields['players'].queryset = qs
        if division:
            current = division.teams.filter(player2__isnull=True).values_list('player1_id', flat=True)
            self.fields['players'].initial = list(current)


class DivisionPairsForm(forms.Form):
    """For double/mixed-discipline divisions – select existing pairs."""
    pairs = forms.ModelMultipleChoiceField(
        queryset=Team.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label=_("Teams"),
    )

    def __init__(self, *args, division=None, owner=None, **kwargs):
        """Configure pair choices and initial selections.

        Args:
            *args: Positional arguments passed to ``Form``.
            division: Division used to determine discipline and initial pairs.
            owner: User used to scope pair choices.
            **kwargs: Keyword arguments passed to ``Form``.
        """
        super().__init__(*args, **kwargs)
        if division and division.discipline == 'free_double':
            # Free doubles: any pair (same-gender or mixed) is allowed
            qs = Team.objects.filter(
                player2__isnull=False
            ).select_related('player1', 'player2').order_by('name')
        elif division and division.discipline == 'mixed':
            # Mixed: one player of each gender
            qs = Team.objects.filter(
                player2__isnull=False
            ).exclude(
                player1__gender=F('player2__gender')
            ).select_related('player1', 'player2').order_by('name')
        else:
            # Double: both players same gender
            qs = Team.objects.filter(
                player2__isnull=False,
                player1__gender=F('player2__gender')
            ).select_related('player1', 'player2').order_by('name')
        if owner is not None:
            qs = qs.filter(player1__owner=owner)
        self.fields['pairs'].queryset = qs
        if division:
            self.fields['pairs'].initial = division.teams.values_list('pk', flat=True)


def get_participants_form(division, data=None, owner=None):
    """Factory: returns the right form type for the division's discipline."""
    if division.discipline == 'single':
        return DivisionPlayersForm(data, division=division, owner=owner)
    return DivisionPairsForm(data, division=division, owner=owner)


class MatchResultForm(forms.ModelForm):
    """Form used to record match score and winner."""

    class Meta:
        model = Match
        fields = ['score', 'winner']
        widgets = {
            'score': forms.TextInput(attrs={'placeholder': '21-15, 18-21, 21-18'}),
        }

    def __init__(self, *args, **kwargs):
        """Limit winner choices to teams participating in the match.

        Args:
            *args: Positional arguments passed to ``ModelForm``.
            **kwargs: Keyword arguments passed to ``ModelForm``.
        """
        super().__init__(*args, **kwargs)
        match = self.instance
        self.points_to_win = 21
        if match and match.division.tournament.scoring_model == 'best_of_5_15':
            self.points_to_win = 15
        self.max_set_score = 30
        if match:
            pks = [match.team1.pk]
            if match.team2:
                pks.append(match.team2.pk)
            self.fields['winner'].queryset = (
                type(match.team1).objects.filter(pk__in=pks)
            )

    def clean_score(self):
        """Validate score format and scoring-model rules.

        Returns:
            str: Normalized score string.

        Raises:
            forms.ValidationError: If the submitted score is invalid.
        """
        score = (self.cleaned_data.get('score') or '').strip()
        if not score:
            return score

        # 1. Parse
        try:
            sets = _parse_score(score)
        except ValueError as exc:
            raise forms.ValidationError(str(exc))

        if self.instance.division.tournament.scoring_model == 'timed':
            if len(sets) != 1:
                raise forms.ValidationError(
                    _("A timed match has one final score. Enter the points for both teams.")
                )
            a, b = sets[0]
            if a == b and self.instance.bracket_slot is not None:
                raise forms.ValidationError(
                    _("If the score is tied when time is up, play one deciding point and enter the final score.")
                )
            return f'{a}-{b}'

        # 2. Number of sets: 2 or 3 (best of 3)
        if not (2 <= len(sets) <= 3):
            raise forms.ValidationError(
                _("A badminton match is best of 3 sets – provide 2 or 3 sets.")
            )

        # 3. Each set must be a legal BWF score
        for a, b in sets:
            err = _validate_set(a, b, self.points_to_win, self.max_set_score)
            if err:
                raise forms.ValidationError(_("Invalid set: %(err)s") % {'err': err})

        # 4. The eventual winner must have exactly 2 set-wins
        t1_sets = sum(1 for a, b in sets if a > b)
        t2_sets = sum(1 for a, b in sets if b > a)
        if max(t1_sets, t2_sets) != 2:
            raise forms.ValidationError(
                _("The winner must have exactly 2 set wins (current count: %(t1)s–%(t2)s).") % {'t1': t1_sets, 't2': t2_sets}
            )

        # 5. If 3 sets were played the first two cannot both go to the same team
        if len(sets) == 3:
            a1, b1 = sets[0]
            a2, b2 = sets[1]
            t1_first2 = (a1 > b1) + (a2 > b2)
            if t1_first2 == 2 or t1_first2 == 0:
                raise forms.ValidationError(
                    _("Third set is unnecessary: one player already won the first two sets.")
                )

        return score

    def clean(self):
        """Validate winner selection against parsed set results.

        Returns:
            dict: Cleaned form data with status set to ``completed`` when valid.

        Raises:
            forms.ValidationError: If winner does not match computed set winner.
        """
        cleaned = super().clean()
        cleaned.setdefault('status', self.instance.status)
        score = (cleaned.get('score') or '').strip()
        winner = cleaned.get('winner')

        if not score:
            return cleaned

        match = self.instance
        if not match or not match.team1 or not match.team2:
            return cleaned

        if match.division.tournament.scoring_model == 'timed':
            try:
                score_t1, score_t2 = _parse_score(score)[0]
            except (ValueError, IndexError):
                return cleaned
            if score_t1 == score_t2:
                cleaned['winner'] = None  # drawn match: no winner, one point each
                cleaned['status'] = 'completed'
                return cleaned
            expected_winner = match.team1 if score_t1 > score_t2 else match.team2
            if winner and winner.pk != expected_winner.pk:
                raise forms.ValidationError(
                    _("Winner does not match the final score: %(winner)s has more points, but you selected %(selected)s.")
                    % {'winner': expected_winner.name, 'selected': winner.name}
                )
            cleaned['winner'] = expected_winner
            cleaned['status'] = 'completed'
            return cleaned

        if not winner:
            return cleaned

        try:
            sets = _parse_score(score)
        except ValueError:
            return cleaned  # already raised in clean_score

        t1_sets = sum(1 for a, b in sets if a > b)
        t2_sets = sum(1 for a, b in sets if b > a)
        if t1_sets == t2_sets:
            return cleaned  # already caught above

        expected_winner = match.team1 if t1_sets > t2_sets else match.team2
        if winner.pk != expected_winner.pk:
            raise forms.ValidationError(
                _("Winner does not match the score: according to the result %(winner)s won (%(t1)s–%(t2)s sets), but you selected %(selected)s as winner.") % {'winner': expected_winner.name, 't1': t1_sets, 't2': t2_sets, 'selected': winner.name}
            )
        # Auto-complete the match when score + winner are valid
        cleaned['status'] = 'completed'
        return cleaned


class SelfReportResultForm(MatchResultForm):
    """Result form for players: set points arrive as number inputs and the winner is derived.

    Field names are ``s<set>_1`` (team 1 points) and ``s<set>_2`` (team 2 points).
    All score rules are inherited from ``MatchResultForm``.
    """

    def __init__(self, data=None, *args, instance=None, **kwargs):
        """Translate the raw set inputs into the ``score``/``winner`` data of the parent form.

        Args:
            data: Submitted POST data, or ``None`` for an unbound form.
            instance: Match the result is reported for.
        """
        timed = instance.division.tournament.scoring_model == 'timed'
        self.set_count = 1 if timed else 3
        self.input_max = 99 if timed else 30
        self.input_error = None
        raw = {}
        if data is not None:
            for n in range(1, self.set_count + 1):
                for side in (1, 2):
                    raw[f's{n}_{side}'] = (data.get(f's{n}_{side}') or '').strip()
            data = self._build_data(raw, instance)
        super().__init__(data, *args, instance=instance, **kwargs)
        self.rows = [
            {
                'team': team,
                'inputs': [
                    {'name': f's{n}_{side}', 'set': n, 'value': raw.get(f's{n}_{side}', '')}
                    for n in range(1, self.set_count + 1)
                ],
            }
            for side, team in ((1, instance.team1), (2, instance.team2))
        ]

    def _build_data(self, raw, instance):
        """Assemble ``score`` and ``winner`` from the raw set inputs."""
        sets = []
        for n in range(1, self.set_count + 1):
            a, b = raw[f's{n}_1'], raw[f's{n}_2']
            if not a and not b:
                continue
            if not all(v.isascii() and v.isdigit() and len(v) <= 2 for v in (a, b)):
                self.input_error = _("Enter the points for both teams in every set you played.")
                break
            sets.append((int(a), int(b)))
        t1_sets = sum(1 for a, b in sets if a > b)
        t2_sets = sum(1 for a, b in sets if b > a)
        winner = ''
        if t1_sets > t2_sets:
            winner = instance.team1.pk
        elif t2_sets > t1_sets:
            winner = instance.team2.pk
        return {'score': ', '.join(f'{a}-{b}' for a, b in sets), 'winner': winner}

    def clean(self):
        """Require a complete, valid result before the match can be completed."""
        if self.input_error:
            raise forms.ValidationError(self.input_error)
        cleaned = super().clean()
        if 'score' not in self._errors and cleaned.get('status') != 'completed':
            raise forms.ValidationError(_("Enter the result of the match."))
        return cleaned


class WalkoverForm(forms.Form):
    """Record a walk-over: just pick which team remains (the winner)."""
    winner = forms.ModelChoiceField(
        queryset=None,
        empty_label=None,
        label=_("Winner (the player who shows up)"),
    )

    def __init__(self, *args, match=None, **kwargs):
        """Limit walkover winner choices to teams in the match.

        Args:
            *args: Positional arguments passed to ``Form``.
            match: Match whose teams are valid walkover winners.
            **kwargs: Keyword arguments passed to ``Form``.
        """
        super().__init__(*args, **kwargs)
        if match:
            from players.models import Team
            pks = [match.team1.pk]
            if match.team2:
                pks.append(match.team2.pk)
            self.fields['winner'].queryset = Team.objects.filter(pk__in=pks)


# ---------------------------------------------------------------------------
# TournamentDay forms
# ---------------------------------------------------------------------------

class TournamentDayForm(forms.ModelForm):
    """Form for creating and editing a single TournamentDay."""

    class Meta:
        model = TournamentDay
        fields = ['day_number', 'date', 'start_time', 'end_time', 'court_count', 'buffer_minutes']
        widgets = {
            'day_number':     forms.NumberInput(attrs={'style': 'width:3.5rem'}),
            'date':           forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'start_time':     forms.TimeInput(attrs={'type': 'time'}),
            'end_time':       forms.TimeInput(attrs={'type': 'time'}),
            'court_count':    forms.NumberInput(attrs={'style': 'width:3.5rem'}),
            'buffer_minutes': forms.NumberInput(attrs={'style': 'width:4rem'}),
        }


TournamentDayFormSet = inlineformset_factory(
    Tournament, TournamentDay,
    form=TournamentDayForm,
    extra=0, can_delete=True, min_num=1, validate_min=True,
)
